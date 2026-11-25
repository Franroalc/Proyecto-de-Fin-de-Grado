"""Evaluación explicable: cualquier solución factible precede a una inviable."""

from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from .models import Cromosoma, ProblemaPlanificacion, TipoTurno, Turno


@dataclass(frozen=True)
class Incumplimiento:
    """Diagnóstico de una infracción dura con sus identificadores, si se conocen."""

    codigo: str
    detalle: str
    enfermero_id: str | None = None
    turno_id: str | None = None


@dataclass(frozen=True)
class Evaluacion:
    """Infracciones duras y coste blando con su desglose ponderado."""

    incumplimientos: tuple[Incumplimiento, ...]
    penalizacion_blanda: float
    desglose_blandas: dict[str, float]

    @property
    def factible(self) -> bool:
        return not self.incumplimientos

    @property
    def clave(self) -> tuple[int, float]:
        return len(self.incumplimientos), self.penalizacion_blanda


def tramos_diarios(turno: Turno) -> Iterator[tuple[date, float]]:
    """Devuelve una pareja de fecha y horas trabajadas por cada día del turno."""
    cursor = turno.inicio
    while cursor < turno.fin:
        fin = min(turno.fin, datetime.combine(cursor.date() + timedelta(days=1), time()))
        yield cursor.date(), (fin - cursor).total_seconds() / 3600
        cursor = fin


def estado_dia(turnos: list[Turno], fecha: date) -> list[str]:
    """Devuelve los tipos que empiezan ese día, S si continúa un turno o D."""
    comienzos = [t.tipo.value for t in turnos if t.fecha == fecha]
    if comienzos:
        return comienzos
    medianoche = datetime.combine(fecha, time())
    if any(t.inicio < medianoche < t.fin for t in turnos):
        return [TipoTurno.SALIENTE.value]
    return [TipoTurno.DESCANSO.value]


def calcular_fitness(individuo: Cromosoma, problema: ProblemaPlanificacion) -> Evaluacion:
    """Evalúa un gen por plaza con las reglas y el historial del problema.

    Devuelve los incumplimientos y el coste blando. Si la longitud o los IDs
    del cromosoma son inválidos, lanza ValueError.
    """
    puestos = problema.puestos
    if len(individuo) != len(puestos):
        raise ValueError("El cromosoma debe tener exactamente un gen por plaza")
    personal = {e.id: e for e in problema.enfermeros}
    if any(g is not None and (not isinstance(g, str) or g not in personal) for g in individuo):
        raise ValueError("El cromosoma contiene un identificador de enfermero desconocido")
    fallos = []
    actuales = {id_: [] for id_ in personal}
    historial = {id_: [] for id_ in personal}
    for asignacion in problema.historial:
        historial[asignacion.enfermero_id].append(asignacion.turno)

    def fallo(codigo, detalle, enfermero_id=None, turno_id=None):
        fallos.append(Incumplimiento(codigo, detalle, enfermero_id, turno_id))

    for gen, turno in zip(individuo, puestos):
        if gen is None:
            fallo("cobertura", "Plaza requerida sin cubrir", turno_id=turno.id)
            continue
        enfermero = personal[gen]
        actuales[gen].append(turno)
        if any(a.afecta(turno) for a in enfermero.ausencias):
            fallo("ausencia", "El turno intersecta una ausencia", gen, turno.id)
        if not turno.competencias_requeridas <= enfermero.competencias:
            fallo("competencias", "Faltan competencias requeridas", gen, turno.id)

    reglas = problema.restricciones
    metricas = {"horas": [], "noches": [], "festivos": []}
    preferencias = 0.0
    for id_, enfermero in personal.items():
        nuevos = actuales[id_]
        todos = sorted(historial[id_] + nuevos, key=lambda t: (t.inicio, t.id))
        # Todos los pares detectan también turnos contenidos en una guardia.
        for i, anterior in enumerate(todos):
            for siguiente in todos[i + 1:]:
                if siguiente.fecha < problema.inicio:
                    continue
                descanso = max(reglas.descanso_minimo_horas,
                               reglas.descanso_tras_noche_horas if anterior.es_noche else 0,
                               reglas.descanso_tras_guardia_24_horas if anterior.tipo == TipoTurno.GUARDIA_24 else 0)
                if siguiente.inicio >= anterior.fin + timedelta(hours=descanso):
                    break
                if siguiente.inicio < anterior.fin:
                    fallo("solapamiento", f"Coincide con {anterior.id}", id_, siguiente.id)
                else:
                    fallo("descanso", f"Descanso inferior a {descanso:g} h tras {anterior.id}", id_, siguiente.id)

        horas = {"semana": defaultdict(float), "mes": defaultdict(float), "ano": defaultdict(float)}
        periodos_actuales = {k: set() for k in horas}
        dias_actuales = set()
        dias = set()
        for turno in todos:
            for dia, cantidad in tramos_diarios(turno):
                claves = {"semana": dia.isocalendar()[:2], "mes": (dia.year, dia.month), "ano": dia.year}
                dias.add(dia)
                for periodo, clave in claves.items():
                    horas[periodo][clave] += cantidad
                    if turno.fecha >= problema.inicio:
                        periodos_actuales[periodo].add(clave)
                if turno.fecha >= problema.inicio:
                    dias_actuales.add(dia)
        contrato = enfermero.contrato
        for periodo, limite in (("semana", contrato.max_horas_semanales), ("mes", contrato.max_horas_mensuales), ("ano", contrato.max_horas_anuales)):
            if limite is not None:
                for clave in sorted(periodos_actuales[periodo]):
                    if horas[periodo][clave] > limite + 1e-9:
                        fallo(f"horas_{periodo}", f"{clave}: {horas[periodo][clave]:g} h supera {limite:g} h", id_)
        if contrato.max_turnos_periodo is not None and len(nuevos) > contrato.max_turnos_periodo:
            fallo("max_turnos", f"{len(nuevos)} turnos supera {contrato.max_turnos_periodo}", id_)

        def comprobar_racha(fechas, fechas_nuevas, limite, codigo):
            anterior = None
            racha = 0
            for dia in sorted(fechas):
                racha = racha + 1 if anterior is not None and dia == anterior + timedelta(days=1) else 1
                if racha > limite and dia in fechas_nuevas:
                    fallo(codigo, f"{racha} días consecutivos hasta {dia}", id_)
                anterior = dia

        comprobar_racha(dias, dias_actuales, reglas.max_dias_consecutivos, "dias_consecutivos")
        comprobar_racha({t.fecha for t in todos if t.es_noche}, {t.fecha for t in nuevos if t.es_noche}, reglas.max_noches_consecutivas, "noches_consecutivas")
        for preferencia in enfermero.preferencias:
            if problema.inicio <= preferencia.fecha <= problema.fin:
                if preferencia.tipo.value not in estado_dia(todos, preferencia.fecha):
                    preferencias += preferencia.peso
        fraccion = contrato.fraccion_jornada
        metricas["horas"].append(sum(t.duracion_horas for t in nuevos) / fraccion)
        metricas["noches"].append(sum(t.es_noche for t in nuevos) / fraccion)
        metricas["festivos"].append(sum(t.festivo for t in nuevos) / fraccion)

    def desviacion(valores):
        if not valores:
            return 0.0
        media = sum(valores) / len(valores)
        return sum(abs(v - media) for v in valores) / len(valores)

    desglose = {"preferencias": preferencias * reglas.peso_preferencias,
                "equidad_horas": desviacion(metricas["horas"]) * reglas.peso_equidad_horas,
                "equidad_noches": desviacion(metricas["noches"]) * reglas.peso_equidad_noches,
                "equidad_festivos": desviacion(metricas["festivos"]) * reglas.peso_equidad_festivos}
    return Evaluacion(tuple(fallos), sum(desglose.values()), desglose)
