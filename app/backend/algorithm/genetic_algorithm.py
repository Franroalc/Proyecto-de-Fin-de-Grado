"""Algoritmo genético con torneo, cruce, mutación, reparación y elitismo."""

from collections.abc import Callable
from dataclasses import dataclass
from random import Random
from time import perf_counter

from ..domain.fitness import Evaluacion, calcular_fitness
from ..domain.models import Cromosoma, ProblemaPlanificacion, validar_entero, validar_numero
from .operators import cruce, generar_poblacion, mutacion, reparar, seleccion_torneo


@dataclass(frozen=True)
class ConfiguracionAG:
    """Parámetros validados de población, operadores, parada y semilla."""

    tam_poblacion: int = 30
    generaciones: int = 50
    prob_cruce: float = 0.85
    prob_mutacion: float = 0.08
    elitismo: int = 2
    tam_torneo: int = 3
    paciencia: int = 15
    semilla: int | None = None
    reparacion: str = "adaptativa"

    def __post_init__(self) -> None:
        if self.reparacion not in ("adaptativa", "aleatoria", "mrv"):
            raise ValueError("reparacion debe ser adaptativa, aleatoria o mrv")
        validar_entero(self.tam_poblacion, "tam_poblacion", 2)
        validar_entero(self.generaciones, "generaciones")
        validar_entero(self.elitismo, "elitismo", 1)
        if self.elitismo >= self.tam_poblacion:
            raise ValueError("elitismo debe ser inferior a tam_poblacion")
        validar_entero(self.tam_torneo, "tam_torneo", 1)
        validar_entero(self.paciencia, "paciencia", 1)
        if self.semilla is not None and type(self.semilla) is not int:
            raise ValueError("semilla debe ser un entero o null")
        for nombre in ("prob_cruce", "prob_mutacion"):
            valor = getattr(self, nombre)
            validar_numero(valor, nombre)
            if valor > 1:
                raise ValueError(f"{nombre} debe estar entre 0 y 1")


@dataclass(frozen=True)
class ProgresoGeneracion:
    """Evaluación del mejor individuo de una generación, incluida la inicial."""

    generacion: int
    incumplimientos_duros: int
    penalizacion_blanda: float


@dataclass(frozen=True)
class ResultadoAG:
    """Mejor cromosoma, evaluación, evolución y metadatos de la búsqueda."""

    cromosoma: Cromosoma
    evaluacion: Evaluacion
    historial: tuple[ProgresoGeneracion, ...]
    duracion_segundos: float
    configuracion: ConfiguracionAG


def algoritmo_genetico(
    problema: ProblemaPlanificacion,
    config: ConfiguracionAG | None = None,
    *,
    comprobar: Callable[[], None] | None = None,
    informar: Callable[[ProgresoGeneracion], None] | None = None,
) -> ResultadoAG:
    """Busca un cuadrante para el problema y devuelve el mejor individuo evaluado.

    `comprobar` puede interrumpir la búsqueda mediante una excepción.
    `informar` recibe el progreso de cada generación evaluada.
    """
    config = config or ConfiguracionAG()
    inicio = perf_counter()
    rng = Random(config.semilla)
    ids = tuple(e.id for e in problema.enfermeros)
    poblacion = generar_poblacion(config.tam_poblacion, problema, rng, comprobar, config.reparacion)
    progreso = []
    mejor_clave = None
    estancamiento = 0
    cache: dict[Cromosoma, Evaluacion] = {}
    for generacion in range(config.generaciones + 1):
        evaluaciones = []
        for individuo in poblacion:
            if comprobar:
                comprobar()
            if individuo not in cache:
                cache[individuo] = calcular_fitness(individuo, problema)
            evaluaciones.append(cache[individuo])
        orden = sorted(range(len(poblacion)), key=lambda i: evaluaciones[i].clave)
        mejor = poblacion[orden[0]]
        evaluacion = evaluaciones[orden[0]]
        progreso.append(ProgresoGeneracion(generacion, *evaluacion.clave))
        if informar:
            informar(progreso[-1])
        if mejor_clave is None or evaluacion.clave < mejor_clave:
            mejor_clave = evaluacion.clave
            estancamiento = 0
        else:
            estancamiento += 1
        if generacion == config.generaciones or evaluacion.clave == (0, 0) or estancamiento >= config.paciencia:
            break
        nueva = [poblacion[i] for i in orden[:config.elitismo]]
        cache = {individuo: cache[individuo] for individuo in nueva}
        while len(nueva) < config.tam_poblacion:
            padre = seleccion_torneo(poblacion, evaluaciones, rng, config.tam_torneo)
            madre = seleccion_torneo(poblacion, evaluaciones, rng, config.tam_torneo)
            hijo = cruce(padre, madre, rng) if rng.random() < config.prob_cruce else padre
            hijo = mutacion(hijo, ids, rng, config.prob_mutacion)
            nueva.append(reparar(hijo, problema, rng, comprobar, config.reparacion))
        poblacion = nueva
    return ResultadoAG(mejor, evaluacion, tuple(progreso), perf_counter() - inicio, config)
