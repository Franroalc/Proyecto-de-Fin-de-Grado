"""Operadores sin estado aleatorio global ni modificación de los progenitores."""
from random import Random
from .fitness import calcular_fitness
from .models import Cromosoma, ProblemaPlanificacion


def seleccion_torneo(poblacion, evaluaciones, rng: Random, k: int = 3) -> Cromosoma:
    if not poblacion or len(poblacion) != len(evaluaciones) or k < 1:
        raise ValueError("Torneo inválido")
    indices = rng.sample(range(len(poblacion)), min(k, len(poblacion)))
    return poblacion[min(indices, key=lambda i: evaluaciones[i].clave)]


def cruce(padre1: Cromosoma, padre2: Cromosoma, rng: Random) -> Cromosoma:
    if len(padre1) != len(padre2):
        raise ValueError("Los padres deben tener igual longitud")
    if len(padre1) < 2:
        return padre1
    punto = rng.randrange(1, len(padre1))
    return padre1[:punto] + padre2[punto:]


def mutacion(individuo: Cromosoma, ids: tuple[str, ...], rng: Random, prob: float = 0.1) -> Cromosoma:
    if not 0 <= prob <= 1:
        raise ValueError("La probabilidad debe estar entre 0 y 1")
    opciones = ids + (None,)
    return tuple(rng.choice(opciones) if rng.random() < prob else gen for gen in individuo)


def reparar(individuo: Cromosoma, problema: ProblemaPlanificacion, rng: Random, comprobar=None) -> Cromosoma:
    """Reconstruye conservando genes viables y rellenando huecos.

    Añade un enfermero solo cuando desaparece una falta de cobertura sin crear
    otra infracción dura. Deja None si no encuentra un candidato válido.
    Un hueco no demuestra que el problema sea imposible.
    """
    puestos = problema.puestos
    if len(individuo) != len(puestos):
        raise ValueError("Longitud del cromosoma incorrecta")
    solucion = [None] * len(puestos)
    orden = list(range(len(puestos)))
    rng.shuffle(orden)
    carga = {e.id: 0.0 for e in problema.enfermeros}
    for i in orden:
        if comprobar:
            comprobar()
        turno = puestos[i]
        candidatos = [e for e in problema.enfermeros
                      if turno.competencias_requeridas <= e.competencias
                      and not any(a.afecta(turno) for a in e.ausencias)]
        rng.shuffle(candidatos)
        candidatos.sort(key=lambda e: (e.id != individuo[i], carga[e.id] / e.contrato.fraccion_jornada))
        base = len(calcular_fitness(tuple(solucion), problema).incumplimientos)
        for enfermero in candidatos:
            if comprobar:
                comprobar()
            solucion[i] = enfermero.id
            if len(calcular_fitness(tuple(solucion), problema).incumplimientos) < base:
                carga[enfermero.id] += turno.duracion_horas
                break
            solucion[i] = None
    return tuple(solucion)


def generar_poblacion(tamano: int, problema: ProblemaPlanificacion, rng: Random, comprobar=None) -> list[Cromosoma]:
    vacio = (None,) * len(problema.puestos)
    return [reparar(vacio, problema, rng, comprobar) for _ in range(tamano)]
