"""Compara la mejor puntuación disponible en plazos comunes de tiempo de pared."""
import argparse
from dataclasses import asdict, replace
from pathlib import Path
import platform
from random import Random
from time import perf_counter

from app.backend import algoritmo_genetico
from app.backend.algorithm.operators import generar_poblacion, reparar
from app.backend.domain.fitness import calcular_fitness
from .escenarios import INSTANCIAS
from app.backend.io.serialization import cargar_problema
from .evaluar import CONFIG
from .metricas import RESULTADOS, comparar_pares, exportar, estadistica


SEMILLAS = tuple(range(101, 116))
PLAZOS = {"equidad": (0.05, 0.15, 0.30), "uci_con_refuerzo": (0.5, 1.5, 3.0)}
# El reloj determina el presupuesto. Estos topes solo hacen finita la búsqueda.
CONFIG_RELOJ = replace(CONFIG, generaciones=1000, paciencia=1001)


class FinMedicion(Exception):
    """Se ha cruzado el último punto de observación."""


def traza_ag(problema, config, plazo):
    inicio = perf_counter()
    traza = []
    por_generacion = config.tam_poblacion - config.elitismo

    def informar(progreso):
        segundos = perf_counter() - inicio
        if segundos > plazo:
            raise FinMedicion
        clave = progreso.incumplimientos_duros, progreso.penalizacion_blanda
        traza.append((segundos, config.tam_poblacion + progreso.generacion * por_generacion, clave))

    try:
        algoritmo_genetico(problema, config, informar=informar)
    except FinMedicion:
        pass
    return traza


def traza_repetida(problema, config, plazo):
    inicio = perf_counter()
    rng = Random(config.semilla)
    inicial = generar_poblacion(config.tam_poblacion, problema, rng, estrategia=config.reparacion)
    mejor = min(calcular_fitness(c, problema).clave for c in inicial)
    evaluados = config.tam_poblacion
    traza = []
    vacio = (None,) * len(problema.puestos)
    while (segundos := perf_counter() - inicio) <= plazo:
        traza.append((segundos, evaluados, mejor))
        if mejor == (0, 0):
            break
        candidato = reparar(vacio, problema, rng, estrategia=config.reparacion)
        clave = calcular_fitness(candidato, problema).clave
        mejor = min(mejor, clave)
        evaluados += 1
    return traza


def corte(traza, plazo):
    return next((punto for punto in reversed(traza) if punto[0] <= plazo), (None, 0, (None, None)))


def medir(nombre, problema, semilla, plazos):
    config = replace(CONFIG_RELOJ, semilla=semilla)
    metodos = [("genetico", traza_ag), ("construccion", traza_repetida)]
    if semilla % 2 == 0:
        metodos.reverse()
    trazas = {nombre: funcion(problema, config, plazos[-1]) for nombre, funcion in metodos}
    ag, repetida = trazas["genetico"], trazas["construccion"]
    if ag and repetida and ag[0][2] != repetida[0][2]:
        raise ValueError("Las trazas deben coincidir en la puntuación de la población inicial")
    for plazo in plazos:
        for orden, (metodo, _) in enumerate(metodos, start=1):
            disponible, candidatos, (h, b) = corte(trazas[metodo], plazo)
            yield {"escenario": nombre, "semilla": semilla, "plazo_segundos": plazo, "metodo": metodo,
                   "orden": orden, "ultimo_hito_segundos": disponible, "candidatos_con_puntuacion": candidatos,
                   "duras": h, "coste_blando": b}


def resumir(filas):
    grupos = {}
    for fila in filas:
        grupo = grupos.setdefault((fila["escenario"], fila["plazo_segundos"]), {})
        grupo.setdefault(fila["semilla"], {})[fila["metodo"]] = fila

    def clave(fila):
        return None if fila["duras"] is None else (fila["duras"], fila["coste_blando"])

    for (nombre, plazo), grupo in grupos.items():
        parejas = [(par["genetico"], par["construccion"]) for par in grupo.values()]
        resumen_metodos = {}
        for metodo in ("genetico", "construccion"):
            muestras = [par[metodo] for par in grupo.values()]
            factibles = [f["coste_blando"] for f in muestras if f["duras"] == 0]
            resumen_metodos[metodo] = {
                "con_resultado": sum(f["duras"] is not None for f in muestras),
                "factibles": len(factibles),
                "candidatos_con_puntuacion": estadistica([f["candidatos_con_puntuacion"] for f in muestras]),
                "coste_blando_factibles": estadistica(factibles) if factibles else None,
            }
        yield {"escenario": nombre, "plazo_segundos": plazo, "semillas": len(grupo),
               **resumen_metodos, **comparar_pares([(clave(ag), clave(base)) for ag, base in parejas])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path, default=RESULTADOS)
    args = parser.parse_args()
    filas = []
    for nombre, plazos in PLAZOS.items():
        problema = cargar_problema(INSTANCIAS / f"{nombre}.json")
        # Ambos métodos arrancan con las mismas cachés de instancia ya usadas.
        for cromosoma in generar_poblacion(1, problema, Random(0), estrategia=CONFIG_RELOJ.reparacion):
            calcular_fitness(cromosoma, problema)
        for semilla in SEMILLAS:
            filas.extend(medir(nombre, problema, semilla, plazos))
        print(f"{nombre}: {len(SEMILLAS)} pares medidos", flush=True)
    exportar(args.salida, "tiempo_pared", filas,
             {"python": platform.python_version(), "sistema": platform.platform(),
              "semillas": SEMILLAS, "plazos_segundos": PLAZOS, "configuracion": asdict(CONFIG_RELOJ),
              "resumen": list(resumir(filas)), "ejecuciones": filas})


if __name__ == "__main__":
    main()
