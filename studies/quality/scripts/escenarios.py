"""Instancias de calidad y comprobaciones dirigidas de la frontera temporal."""
from dataclasses import replace
from datetime import time
from itertools import product
from pathlib import Path

from app.backend.domain.fitness import calcular_fitness
from app.backend.domain.models import TipoTurno
from app.backend.io.serialization import cargar_problema
from .metricas import diagnostico


INSTANCIAS = Path(__file__).resolve().parents[1] / "scenarios" / "json"
NOMBRES = ("equidad", "uci_con_refuerzo", "uci_con_baja", "frontera_temporal")


def escenarios():
    for nombre in NOMBRES:
        yield nombre, cargar_problema(INSTANCIAS / f"{nombre}.json")


def comprobar_frontera(problema):
    """Compara un testigo con asignaciones dirigidas que ejercitan cada límite."""
    casos = {
        "testigo": (("C", "B", "D", "A"), []),
        "descanso_arrastrado": (("A", "B", "D", "A"), ["descanso"]),
        "tope_octubre": (("B", "C", "D", "A"), ["horas_mes"]),
        "tope_semana_del_domingo": (("B", "B", "D", "A"), ["horas_semana", "horas_mes"]),
        "descanso_tras_noche_de_domingo": (("C", "B", "B", "A"), ["descanso"]),
        "saldo_nueva_semana_y_nuevo_mes": (("C", "B", "D", "B"), []),
    }
    pruebas = {}

    def comprobar(nombre, variante, cromosoma, esperados, detalles=None):
        evaluacion = calcular_fitness(cromosoma, variante)
        observados = [fallo.codigo for fallo in evaluacion.incumplimientos]
        if observados != esperados:
            raise ValueError(f"{nombre}: se esperaba {esperados}, se obtuvo {observados}")
        if detalles is not None and [fallo.detalle for fallo in evaluacion.incumplimientos] != detalles:
            raise ValueError(f"{nombre}: el evaluador imputó horas a un período incorrecto")
        pruebas[nombre] = {"asignaciones": dict(zip(
            (turno.id for turno in variante.puestos), cromosoma)), "codigos": observados,
            "incumplimientos": diagnostico(evaluacion)}

    for nombre, (cromosoma, esperados) in casos.items():
        comprobar(nombre, problema, cromosoma, esperados)

    # Bruno llega a la medianoche del 31 con 30 h de octubre más el tramo de 22 a 24.
    cierre, *resto = problema.turnos
    noche = replace(cierre, tipo=TipoTurno.NOCHE, hora_inicio=time(22))
    for limite in (32, 31):
        personas = tuple(
            replace(e, contrato=replace(e.contrato, max_horas_mensuales=limite)) if e.id == "B" else e
            for e in problema.enfermeros)
        variante = replace(problema, turnos=(noche, *resto), enfermeros=personas)
        detalles = [] if limite == 32 else ["(2026, 10): 32 h supera 31 h"]
        comprobar(f"cierre_mes_limite_{limite}", variante, ("B", "C", "D", "A"),
                  ["horas_mes"] if detalles else [], detalles)
        pruebas[f"cierre_mes_limite_{limite}"]["tope_mensual_horas"] = limite

    # El martes empieza justo 24 h después de acabar la noche. Se suman 6 h del lunes.
    for duracion in (18, 19):
        martes = replace(problema.turnos[-1], duracion_horas=duracion)
        variante = replace(problema, turnos=(*problema.turnos[:-1], martes))
        detalles = [] if duracion == 18 else ["(2026, 45): 25 h supera 24 h"]
        comprobar(f"cierre_semana_turno_{duracion}h", variante, ("C", "B", "D", "B"),
                  ["horas_semana"] if detalles else [], detalles)
        pruebas[f"cierre_semana_turno_{duracion}h"]["duracion_turno_horas"] = duracion
    return pruebas


def optimo_frontera(problema):
    """Enumera las asignaciones completas compatibles con los dominios de entrada."""
    dominios = [tuple(e.id for e in problema.candidatos_por_turno[t.id]) for t in problema.puestos]
    total = factibles = 0
    mejor = None
    for cromosoma in product(*dominios):
        total += 1
        evaluacion = calcular_fitness(cromosoma, problema)
        if evaluacion.factible:
            factibles += 1
            if mejor is None or evaluacion.clave < mejor[0]:
                mejor = (evaluacion.clave, cromosoma)
    if mejor is None:
        raise ValueError("La frontera temporal debe admitir un cuadrante factible")
    return {"asignaciones_evaluadas": total, "asignaciones_factibles": factibles,
            "coste_blando_optimo": mejor[0][1],
            "testigo_optimo": dict(zip((t.id for t in problema.puestos), mejor[1]))}
