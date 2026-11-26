"""Instancias de calidad y comprobaciones dirigidas de la frontera temporal."""
from pathlib import Path

from app.backend.domain.fitness import calcular_fitness
from app.backend.io.serialization import cargar_problema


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
    for nombre, (cromosoma, esperados) in casos.items():
        evaluacion = calcular_fitness(cromosoma, problema)
        observados = [fallo.codigo for fallo in evaluacion.incumplimientos]
        if observados != esperados:
            raise ValueError(f"{nombre}: se esperaba {esperados}, se obtuvo {observados}")
        pruebas[nombre] = {"asignaciones": dict(zip(
            (turno.id for turno in problema.puestos), cromosoma)), "codigos": observados}
    return pruebas
