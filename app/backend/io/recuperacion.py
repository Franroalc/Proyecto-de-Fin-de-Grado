"""Reconstrucción de una ejecución archivada, sin volver a lanzar la búsqueda."""

from ..algorithm.genetic_algorithm import ConfiguracionAG, ProgresoGeneracion, ResultadoAG
from ..domain.fitness import calcular_fitness
from ..domain.models import ProblemaPlanificacion, validar_entero, validar_numero
from .serialization import resultado_a_dict


def recuperar_ejecucion(
    datos: object, problema: ProblemaPlanificacion, config: ConfiguracionAG,
) -> dict | None:
    """Valida genes y evolución archivados y devuelve el resultado JSON si los hay."""
    if datos is None:
        return None
    if not isinstance(datos, dict) or not isinstance(datos.get("genes"), list):
        raise ValueError("Faltan las asignaciones del escenario")
    genes = tuple(datos["genes"])
    evaluacion = calcular_fitness(genes, problema)
    filas = datos["evolucion"]
    if not isinstance(filas, list) or not 1 <= len(filas) <= config.generaciones + 1:
        raise ValueError("Evolución del escenario inválida")
    historial = []
    for i, fila in enumerate(filas):
        progreso = ProgresoGeneracion(**fila)
        validar_entero(progreso.generacion, "generación")
        validar_entero(progreso.incumplimientos_duros, "incumplimientos")
        validar_numero(progreso.penalizacion_blanda, "penalización")
        if progreso.generacion != i:
            raise ValueError("Las generaciones deben ser consecutivas")
        historial.append(progreso)
    if evaluacion.clave != (progreso.incumplimientos_duros, progreso.penalizacion_blanda):
        raise ValueError("Las asignaciones guardadas no coinciden con la evaluación")
    duracion = datos["duracion_segundos"]
    validar_numero(duracion, "duración")
    return resultado_a_dict(ResultadoAG(genes, evaluacion, tuple(historial), duracion, config), problema)
