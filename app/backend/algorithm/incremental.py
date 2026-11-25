"""Deltas de una inserción en una plaza vacía. El evaluador final vive en domain."""

from bisect import bisect_left, bisect_right
from collections import defaultdict
from contextlib import ExitStack
from datetime import timedelta

from ..domain.models import TipoTurno


def _guardar(cambio, tabla, clave, valor):
    if clave in tabla:
        cambio.callback(tabla.__setitem__, clave, tabla[clave])
    else:
        cambio.callback(tabla.__delitem__, clave)
    tabla[clave] = valor


def _insertar(cambio, lista, indice, valor):
    lista.insert(indice, valor)
    cambio.callback(lista.pop, indice)


class Racha:
    def __init__(self, limite):
        self.limite = limite
        self.dias = set()
        self.actuales = set()

    def agregar(self, dia, actual, cambio):
        """Solo la racha que contiene el día puede generar nuevos fallos."""
        if dia in self.actuales or (not actual and dia in self.dias):
            return 0
        inicio = dia
        while inicio - 1 in self.dias:
            inicio -= 1
        fallos = int(actual and dia - inicio >= self.limite)
        if dia not in self.dias:
            self.dias.add(dia)
            cambio.callback(self.dias.remove, dia)
            # Antes de unir los dos tramos, el derecho empezaba en dia + 1.
            siguiente = dia + 1
            while siguiente in self.dias and siguiente <= dia + self.limite:
                fallos += siguiente in self.actuales and siguiente - inicio >= self.limite
                siguiente += 1
        if actual:
            self.actuales.add(dia)
            cambio.callback(self.actuales.remove, dia)
        return fallos


class CalendarioPersona:
    def __init__(self, persona, problema):
        self.persona = persona
        self.reglas = problema.restricciones
        self.inicios = []
        self.disponibles = []
        self.periodos = {}
        self.dias = Racha(self.reglas.max_dias_consecutivos)
        self.noches = Racha(self.reglas.max_noches_consecutivas)
        self.totales = dict(turnos=0, horas=0., noches=0, festivos=0)
        self.preferencias = defaultdict(list)
        for pref in persona.preferencias:
            if problema.inicio <= pref.fecha <= problema.fin:
                self.preferencias[pref.fecha].append(pref)
        self.comienzos = {}
        self.salientes = set()
        self.coste_dia = {dia: sum(p.peso for p in prefs if p.tipo != TipoTurno.DESCANSO)
                          for dia, prefs in self.preferencias.items()}

    def _intervalo(self, t, cambio):
        descanso = max(self.reglas.descanso_minimo_horas,
                       self.reglas.descanso_tras_noche_horas if t.es_noche else 0,
                       self.reglas.descanso_tras_guardia_24_horas if t.tipo == TipoTurno.GUARDIA_24 else 0)
        libre = t.fin + timedelta(hours=descanso)
        clave = (t.inicio, t.id)
        i = bisect_right(self.inicios, clave)
        j = bisect_right(self.disponibles, (t.inicio, *clave))
        # i-j predecesores siguen ocupados. Entre los sucesores, cuentan
        # los que empiezan antes de libre. La igualdad permite descanso exacto.
        conflictos = i - j + max(0, bisect_left(self.inicios, (libre,)) - i)
        _insertar(cambio, self.inicios, i, clave)
        fin = (libre, *clave)
        _insertar(cambio, self.disponibles, bisect_right(self.disponibles, fin), fin)
        return conflictos

    def _horas(self, t, actual, cambio):
        contrato = self.persona.contrato
        grupos = defaultdict(list)
        for dia, horas in t.tramos:
            for clave, limite in ((dia.isocalendar()[:2], contrato.max_horas_semanales),
                                  ((dia.year, dia.month, 'mes'), contrato.max_horas_mensuales),
                                  (dia.year, contrato.max_horas_anuales)):
                if limite is not None:
                    grupos[clave, limite].append(horas)
        delta = 0
        for (clave, limite), tramos in grupos.items():
            entradas, total, activo = self.periodos.get(clave, ([], 0., False))
            antes = activo and total > limite + 1e-9
            orden = (t.inicio, t.id)
            pos = bisect_right(entradas, orden, key=lambda entrada: entrada[0])
            _insertar(cambio, entradas, pos, (orden, tramos))
            # Reproducir incluso el orden de sumas += del oráculo cerca de un tope.
            if pos == len(entradas) - 1:
                for h in tramos:
                    total += h
            else:
                total = 0.
                for _, cantidades in entradas:
                    for h in cantidades:
                        total += h
            activo = activo or actual
            delta += int(activo and total > limite + 1e-9) - int(antes)
            _guardar(cambio, self.periodos, clave, (entradas, total, activo))
        return delta

    def _preferencias(self, t, cambio):
        fechas = {t.fecha}
        if t.fecha in self.preferencias:
            tipos = self.comienzos.get(t.fecha, frozenset())
            _guardar(cambio, self.comienzos, t.fecha, tipos | {t.tipo})
        for dia, _ in t.tramos:
            if dia != t.fecha and dia in self.preferencias and dia not in self.salientes:
                self.salientes.add(dia)
                cambio.callback(self.salientes.remove, dia)
                fechas.add(dia)
        for dia in fechas:
            if dia in self.preferencias:
                tipos = self.comienzos.get(dia) or {TipoTurno.SALIENTE if dia in self.salientes else TipoTurno.DESCANSO}
                coste = sum(p.peso for p in self.preferencias[dia] if p.tipo not in tipos)
                _guardar(cambio, self.coste_dia, dia, coste)

    def agregar(self, t, actual, cambio):
        delta = self._intervalo(t, cambio) + self._horas(t, actual, cambio)
        for dia, _ in t.tramos:
            delta += self.dias.agregar(dia.toordinal(), actual, cambio)
        if t.es_noche:
            delta += self.noches.agregar(t.fecha.toordinal(), actual, cambio)
        self._preferencias(t, cambio)
        if actual:
            delta += int(any(a.afecta(t) for a in self.persona.ausencias))
            delta += int(not t.competencias_requeridas <= self.persona.competencias)
            delta += int(self.totales["turnos"] == self.persona.contrato.max_turnos_periodo)
            for clave, cantidad in (("turnos", 1), ("horas", t.duracion_horas),
                                    ("noches", t.es_noche), ("festivos", t.festivo)):
                _guardar(cambio, self.totales, clave, self.totales[clave] + cantidad)
        return delta


class EstadoReparacion:
    """Una transacción por intento. Los cambios anidados se deshacen en orden LIFO."""

    def __init__(self, problema):
        self.problema = problema
        self.genes = [None] * len(problema.puestos)
        self.duras = len(self.genes)
        self.personas = {e.id: CalendarioPersona(e, problema) for e in problema.enfermeros}
        for h in problema.historial:
            self.personas[h.enfermero_id].agregar(h.turno, False, ExitStack())

    def apply(self, plaza, persona):
        if not 0 <= plaza < len(self.genes) or self.genes[plaza] is not None:
            raise ValueError("Se requiere una plaza vacía")
        with ExitStack() as cambio:
            delta = self.personas[persona].agregar(self.problema.puestos[plaza], True, cambio) - 1
            cambio.callback(setattr, self, "duras", self.duras)
            cambio.callback(self.genes.__setitem__, plaza, None)
            self.duras += delta
            self.genes[plaza] = persona
            return cambio.pop_all()

    @staticmethod
    def rollback(cambio):
        cambio.close()

    def retirar_sin_conflictos(self, plaza, comprobar=None):
        """Retira un gen de un estado cuyas únicas faltas son vacantes.

        Las inserciones antiguas no se pueden deshacer fuera de orden.
        Reconstruye solo el calendario del donante y guarda el original.
        """
        persona = self.genes[plaza]
        anterior = self.personas[persona]
        nuevo = CalendarioPersona(anterior.persona, self.problema)
        for h in self.problema.historial:
            if h.enfermero_id == persona:
                nuevo.agregar(h.turno, False, ExitStack())
        for i, gen in enumerate(self.genes):
            if comprobar and i % 64 == 0:
                comprobar()
            if gen == persona and i != plaza:
                nuevo.agregar(self.problema.puestos[i], True, ExitStack())
        with ExitStack() as cambio:
            _guardar(cambio, self.personas, persona, nuevo)
            cambio.callback(self.genes.__setitem__, plaza, persona)
            cambio.callback(setattr, self, "duras", self.duras)
            self.genes[plaza] = None
            self.duras += 1
            return cambio.pop_all()

    def desglose_blandas(self):
        """Materializa la dispersión solo cuando se solicita una comparación."""
        reglas = self.problema.restricciones
        preferencias = sum(sum(p.coste_dia.values()) for p in self.personas.values())
        desglose = {"preferencias": preferencias * reglas.peso_preferencias}
        for clave, peso in (("horas", reglas.peso_equidad_horas), ("noches", reglas.peso_equidad_noches),
                            ("festivos", reglas.peso_equidad_festivos)):
            valores = [p.totales[clave] / p.persona.contrato.fraccion_jornada for p in self.personas.values()]
            media = sum(valores) / len(valores) if valores else 0.
            dispersion = sum(abs(v - media) for v in valores) / len(valores) if valores else 0.
            desglose["equidad_" + clave] = dispersion * peso
        return desglose
