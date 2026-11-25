"""Operadores sin estado aleatorio global ni modificación de los progenitores."""

from collections.abc import Callable, Sequence
from random import Random

from ..domain.fitness import Evaluacion, calcular_fitness
from ..domain.models import Cromosoma, ProblemaPlanificacion


def seleccion_torneo(
    poblacion: Sequence[Cromosoma], evaluaciones: Sequence[Evaluacion], rng: Random, k: int = 3,
) -> Cromosoma:
    """Devuelve el mejor cromosoma de una muestra sin reemplazo de hasta k individuos."""
    if not poblacion or len(poblacion) != len(evaluaciones) or k < 1:
        raise ValueError("Torneo inválido")
    indices = rng.sample(range(len(poblacion)), min(k, len(poblacion)))
    return poblacion[min(indices, key=lambda i: evaluaciones[i].clave)]


def cruce(padre1: Cromosoma, padre2: Cromosoma, rng: Random) -> Cromosoma:
    """Combina dos cromosomas de igual longitud mediante un punto de corte aleatorio."""
    if len(padre1) != len(padre2):
        raise ValueError("Los padres deben tener igual longitud")
    if len(padre1) < 2:
        return padre1
    punto = rng.randrange(1, len(padre1))
    return padre1[:punto] + padre2[punto:]


def mutacion(individuo: Cromosoma, ids: tuple[str, ...], rng: Random, prob: float = 0.1) -> Cromosoma:
    """Sortea por gen si se sustituye por un ID de la plantilla o una vacante."""
    if not 0 <= prob <= 1:
        raise ValueError("La probabilidad debe estar entre 0 y 1")
    opciones = ids + (None,)
    return tuple(rng.choice(opciones) if rng.random() < prob else gen for gen in individuo)


def reparar(
    individuo: Cromosoma,
    problema: ProblemaPlanificacion,
    rng: Random,
    comprobar: Callable[[], None] | None = None,
) -> Cromosoma:
    """Reconstruye conservando genes viables y rellenando huecos.

    Añade un enfermero solo cuando desaparece una falta de cobertura sin crear
    otra infracción dura. Deja None si no encuentra un candidato válido.
    El callback comprobar puede interrumpir la reparación mediante una excepción.
    """
    puestos = problema.puestos
    if len(individuo) != len(puestos):
        raise ValueError("Longitud del cromosoma incorrecta")
    solucion = [None] * len(puestos)
    orden = list(range(len(puestos)))
    rng.shuffle(orden)
    carga = {e.id: 0.0 for e in problema.enfermeros}
    ocupados = {e.id: [] for e in problema.enfermeros}
    # En el cromosoma vacío solo se diagnostican vacantes: el historial es fijo.
    base = len(puestos)
    for i in orden:
        if comprobar:
            comprobar()
        turno = puestos[i]
        candidatos = list(problema.candidatos_por_turno[turno.id])
        indice, fin = problema.rangos_solapamiento[turno.id]
        rng.shuffle(candidatos)
        candidatos.sort(key=lambda e: (e.id != individuo[i], carga[e.id] / e.contrato.fraccion_jornada))
        for enfermero in candidatos:
            if comprobar:
                comprobar()
            asignados = ocupados[enfermero.id]
            if any(anterior <= indice < limite or indice <= anterior < fin for anterior, limite in asignados):
                continue
            solucion[i] = enfermero.id
            fallos = len(calcular_fitness(solucion, problema).incumplimientos)
            if fallos < base:
                base = fallos
                asignados.append((indice, fin))
                carga[enfermero.id] += turno.duracion_horas
                break
            solucion[i] = None
    return tuple(solucion)


def generar_poblacion(
    tamano: int,
    problema: ProblemaPlanificacion,
    rng: Random,
    comprobar: Callable[[], None] | None = None,
) -> list[Cromosoma]:
    """Construye cada individuo de la población reparando un cromosoma vacío."""
    vacio = (None,) * len(problema.puestos)
    return [reparar(vacio, problema, rng, comprobar) for _ in range(tamano)]
