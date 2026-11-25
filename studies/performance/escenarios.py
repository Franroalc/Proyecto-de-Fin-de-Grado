"""Instancias sintéticas de urgencias y cuadrantes testigo para el benchmark."""

from collections import Counter
from dataclasses import dataclass
from datetime import date, time, timedelta
from random import Random

from app.backend.domain.fitness import calcular_fitness
from app.backend.domain.models import (
    AsignacionHistorica, Ausencia, Contrato, Enfermero, MotivoAusencia,
    Preferencia, ProblemaPlanificacion, Restricciones, TipoTurno, Turno,
)


@dataclass(frozen=True)
class Escenario:
    dias: int
    equipos: tuple[int, int, int]
    cobertura: tuple[int, int, int]
    picos: bool
    bajas: int
    preferencias: int


ESCENARIOS = {
    "S": Escenario(14, (6, 6, 6), (3, 3, 2), False, 4, 2),
    "M": Escenario(28, (14, 12, 16), (7, 6, 5), True, 14, 4),
    "L": Escenario(35, (28, 26, 26), (13, 12, 9), True, 48, 5),
}
INICIO = date(2027, 2, 1)
REGLAS = Restricciones(
    descanso_tras_noche_horas=24, peso_preferencias=3,
    peso_equidad_noches=2, peso_equidad_festivos=2,
)
TURNOS = (
    (TipoTurno.MANANA, time(8), 7),
    (TipoTurno.TARDE, time(15), 7),
    (TipoTurno.NOCHE, time(22), 10),
)


def crear_escenario(nombre):
    """Construye una entrada fija y un testigo que el AG no recibe."""
    escenario = ESCENARIOS[nombre]
    fin = INICIO + timedelta(days=escenario.dias - 1)
    ids = tuple(f"E{i + 1:03d}" for i in range(sum(escenario.equipos)))
    m, t, n = escenario.equipos
    equipos = {
        (TipoTurno.MANANA, 0): ids[:m],
        (TipoTurno.TARDE, 0): ids[m:m + t],
        (TipoTurno.NOCHE, 0): ids[m + t:m + t + n // 2],
        (TipoTurno.NOCHE, 1): ids[m + t + n // 2:],
    }
    rotacion = Counter()
    referencia = {id_: [] for id_ in ids}
    turnos = []
    genes = []
    competencias = {id_: set() for id_ in ids}
    for dia in range(escenario.dias):
        fecha = INICIO + timedelta(days=dia)
        festivo = fecha.weekday() == 6 or dia == 11
        for (tipo, hora, duracion), minimo in zip(TURNOS, escenario.cobertura):
            pico = escenario.picos and fecha.weekday() >= 4 and tipo != TipoTurno.MANANA
            plazas = minimo + pico
            clave = (tipo, dia % 2 if tipo == TipoTurno.NOCHE else 0)
            equipo = equipos[clave]
            asignados = [equipo[(rotacion[clave] + i) % len(equipo)] for i in range(plazas)]
            rotacion[clave] += plazas
            competencia = "triaje" if tipo != TipoTurno.NOCHE else "soporte_urgencias"
            especializadas = 2 if nombre == "L" else 1
            for clase, cantidad, requisitos in (
                (competencia, especializadas, frozenset({competencia})),
                ("general", plazas - especializadas, frozenset()),
            ):
                turno = Turno(f"{fecha}-{tipo.value}-{clase}", fecha, tipo, hora,
                              duracion, cantidad, requisitos, festivo=festivo)
                turnos.append(turno)
                for _ in range(cantidad):
                    id_ = asignados.pop(0)
                    genes.append(id_)
                    referencia[id_].append(turno)
                    competencias[id_].update(requisitos)

    previa = INICIO - timedelta(days=1)
    noche = Turno("historial-N", previa, TipoTurno.NOCHE, time(22), 10)
    primeras_noches = {INICIO + timedelta(days=dia) for dia in (1, 3, 5)}
    relevo = next(id_ for id_ in equipos[(TipoTurno.NOCHE, 1)]
                  if not primeras_noches <= {t.fecha for t in referencia[id_]})
    historial = [AsignacionHistorica(relevo, noche)]
    if nombre != "S":
        guardia = Turno("historial-G24", previa, TipoTurno.GUARDIA_24, time(8), 24)
        historial.append(AsignacionHistorica(equipos[(TipoTurno.MANANA, 0)][-1], guardia))
    for asignacion in historial:
        referencia[asignacion.enfermero_id].append(asignacion.turno)

    rng = Random(731)
    afectados = set(rng.sample(ids, escenario.bajas))
    plantilla = []
    for i, id_ in enumerate(ids):
        ausencias = ()
        if id_ in afectados:
            duracion = 2 if nombre == "L" and i % 3 == 0 else 1
            ventanas = []
            for dia in range(escenario.dias - duracion + 1):
                fecha = INICIO + timedelta(days=dia)
                ausencia = Ausencia(fecha, fecha + timedelta(days=duracion - 1), MotivoAusencia.BAJA)
                if not any(ausencia.afecta(turno) for turno in referencia[id_]):
                    ventanas.append(ausencia)
            if not ventanas:  # Una noche de víspera también puede bloquear una ventana.
                raise ValueError(f"{nombre}: sin ventana para la ausencia de {id_}")
            ausencias = (rng.choice(ventanas),)

        fraccion = 0.8 if i % 7 == 0 and i < m + t else 1.0
        max_turnos = (escenario.dias * 4 + 6) // 7 - int(fraccion < 1)
        contrato = Contrato(fraccion, 42 * fraccion, 170 * fraccion, 1700 * fraccion,
                            max_turnos)
        if i % 3 == 0:
            competencias[id_].add("triaje")
        if i % 4 == 0:
            competencias[id_].add("soporte_urgencias")
        preferencias = tuple(
            Preferencia(INICIO + timedelta(days=dia),
                        rng.choice((TipoTurno.DESCANSO, TipoTurno.MANANA,
                                    TipoTurno.TARDE, TipoTurno.NOCHE)),
                        rng.choice((1.0, 1.0, 2.0)))
            for dia in sorted(rng.sample(range(escenario.dias), escenario.preferencias))
        )
        plantilla.append(Enfermero(id_, id_, contrato, ausencias, preferencias,
                                   frozenset(competencias[id_])))
    problema = ProblemaPlanificacion(INICIO, fin, tuple(plantilla), tuple(turnos),
                                     REGLAS, tuple(historial))
    return problema, tuple(genes)


def verificar_escenario(nombre):
    problema, testigo = crear_escenario(nombre)
    evaluacion = calcular_fitness(testigo, problema)
    if not evaluacion.factible:
        fallos = Counter(fallo.codigo for fallo in evaluacion.incumplimientos)
        raise ValueError(f"Testigo {nombre} inválido: {fallos}. {evaluacion.incumplimientos[:3]}")
    plazas = Counter(turno.tipo.value for turno in problema.puestos)
    return {
        "personas": len(problema.enfermeros),
        "dias": ESCENARIOS[nombre].dias,
        "inicio": problema.inicio.isoformat(),
        "fin": problema.fin.isoformat(),
        "plazas": len(problema.puestos),
        "plazas_por_turno": dict(plazas),
        "plazas_especializadas": sum(bool(t.competencias_requeridas) for t in problema.puestos),
        "horas_pedidas": sum(t.duracion_horas for t in problema.puestos),
        "dias_festivos": len({t.fecha for t in problema.turnos if t.festivo}),
        "ausencias": sum(len(e.ausencias) for e in problema.enfermeros),
        "persona_dias_ausencia": sum(
            (a.fin - a.inicio).days + 1 for e in problema.enfermeros for a in e.ausencias
        ),
        "preferencias": sum(len(e.preferencias) for e in problema.enfermeros),
        "historial": len(problema.historial),
        "fitness_testigo": evaluacion.clave,
    }
