"""Operadores sin estado aleatorio global ni modificación de los progenitores."""

from collections.abc import Callable, Sequence
from contextlib import ExitStack
from random import Random

from ..domain.fitness import Evaluacion
from ..domain.models import Cromosoma, ProblemaPlanificacion
from .incremental import EstadoReparacion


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


def _orden_candidatos(estado, candidatos, heredado, rng):
    candidatos = list(candidatos)
    rng.shuffle(candidatos)
    candidatos.sort(key=lambda e: (e.id != heredado,
                                   estado.personas[e.id].totales["horas"] / e.contrato.fraccion_jornada))
    return candidatos


def _aleatoria(estado, individuo, orden, rng, comprobar):
    problema = estado.problema
    for i in orden:
        if comprobar:
            comprobar()
        candidatos = _orden_candidatos(estado, problema.candidatos_por_turno[problema.puestos[i].id], individuo[i], rng)
        base = estado.duras
        for enfermero in candidatos:
            if comprobar:
                comprobar()
            cambio = estado.apply(i, enfermero.id)
            if estado.duras < base:
                break
            estado.rollback(cambio)


def _admite(estado, plaza, persona):
    base = estado.duras
    with estado.apply(plaza, persona):
        return estado.duras < base


def _insertar_mrv(estado, individuo, orden, rng, comprobar):
    # Las plazas de un mismo turno tienen exactamente el mismo dominio.
    problema = estado.problema
    grupos = {}
    prioridad = {plaza: i for i, plaza in enumerate(orden)}
    for plaza in reversed(orden):
        grupos.setdefault(problema.puestos[plaza].id, []).append(plaza)
    dominios = {turno: {} for turno in grupos}
    por_persona = {e.id: [] for e in problema.enfermeros}
    for turno, plazas in grupos.items():
        for e in problema.candidatos_por_turno[turno]:
            if comprobar:
                comprobar()
            por_persona[e.id].append(turno)
            if _admite(estado, plazas[-1], e.id):
                dominios[turno][e.id] = e

    while grupos:
        turno = min(grupos, key=lambda t: (len(dominios[t]), prioridad[grupos[t][-1]]))
        plazas = grupos[turno]
        plaza = plazas.pop()
        if not plazas:
            del grupos[turno]
        candidatos = dominios[turno]
        if not candidatos:
            continue  # Se intentará una cadena local al finalizar la construcción.
        elegido = _orden_candidatos(estado, candidatos.values(), individuo[plaza], rng)[0]
        estado.apply(plaza, elegido.id)
        for t in por_persona[elegido.id]:
            if comprobar:
                comprobar()
            if t in grupos:
                if _admite(estado, grupos[t][-1], elegido.id):
                    dominios[t][elegido.id] = elegido
                else:
                    dominios[t].pop(elegido.id, None)


def _cubrir_vacantes(estado, orden, rng, comprobar):
    """Busca A→vacante, B→antigua plaza de A. Solo confirma la cadena completa."""
    problema = estado.problema
    for hueco in orden:
        if estado.genes[hueco] is not None:
            continue
        base = estado.duras
        candidatos = problema.candidatos_por_turno[problema.puestos[hueco].id]
        donantes = {e.id for e in candidatos}
        # Un intercambio anterior puede haber habilitado una inserción directa.
        for e in _orden_candidatos(estado, candidatos, None, rng):
            if comprobar:
                comprobar()
            cambio = estado.apply(hueco, e.id)
            if estado.duras < base:
                break
            estado.rollback(cambio)
        if estado.genes[hueco] is not None or not candidatos:
            continue
        intentos = 0
        for origen in orden:
            if comprobar:
                comprobar()
            donante = estado.genes[origen]
            if donante not in donantes:
                continue
            relevos = problema.candidatos_por_turno[problema.puestos[origen].id]
            if not any(e.id != donante for e in relevos):
                continue
            intentos += 1
            with ExitStack() as cadena:
                cadena.enter_context(estado.retirar_sin_conflictos(origen, comprobar))
                cadena.enter_context(estado.apply(hueco, donante))
                if estado.duras == base:
                    for e in _orden_candidatos(estado, relevos, None, rng):
                        if comprobar:
                            comprobar()
                        if e.id == donante:
                            continue
                        cambio = estado.apply(origen, e.id)
                        if estado.duras < base:
                            cadena.pop_all()
                            break
                        estado.rollback(cambio)
            if estado.genes[hueco] is not None or intentos >= 48:
                break


def reparar(individuo: Cromosoma, problema: ProblemaPlanificacion, rng: Random,
            comprobar: Callable[[], None] | None = None, estrategia: str = "adaptativa") -> Cromosoma:
    """Usa MRV directamente o como rescate si quedan vacantes tras la reparación rápida."""
    if len(individuo) != len(problema.puestos):
        raise ValueError("Longitud del cromosoma incorrecta")
    if estrategia not in ("aleatoria", "adaptativa", "mrv"):
        raise ValueError("Estrategia de reparación desconocida")
    orden = list(range(len(individuo)))
    rng.shuffle(orden)
    estado = EstadoReparacion(problema)
    if estrategia != "mrv":
        _aleatoria(estado, individuo, orden, rng, comprobar)
        if estrategia == "aleatoria" or not estado.duras:
            return tuple(estado.genes)
        _cubrir_vacantes(estado, orden, rng, comprobar)
        if not estado.duras:
            return tuple(estado.genes)
    mrv = estado if estrategia == "mrv" else EstadoReparacion(problema)
    _insertar_mrv(mrv, individuo, orden, rng, comprobar)
    if mrv.duras:
        _cubrir_vacantes(mrv, orden, rng, comprobar)
    if mrv is estado:
        return tuple(mrv.genes)
    mejor = min((estado, mrv), key=lambda s: (s.duras, sum(s.desglose_blandas().values())))
    return tuple(mejor.genes)


def generar_poblacion(
    tamano: int,
    problema: ProblemaPlanificacion,
    rng: Random,
    comprobar: Callable[[], None] | None = None,
    estrategia: str = "adaptativa",
) -> list[Cromosoma]:
    """Construye cada individuo de la población reparando un cromosoma vacío."""
    vacio = (None,) * len(problema.puestos)
    return [reparar(vacio, problema, rng, comprobar, estrategia) for _ in range(tamano)]
