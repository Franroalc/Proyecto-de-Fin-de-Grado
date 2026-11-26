"""Compara evolución genética y construcciones independientes a igual presupuesto."""
import argparse
from dataclasses import asdict, replace
from pathlib import Path
import platform
from random import Random
from statistics import mean
from time import perf_counter

from app.backend import ConfiguracionAG, algoritmo_genetico
from app.backend.algorithm.operators import generar_poblacion
from app.backend.domain.fitness import calcular_fitness
from .escenarios import comprobar_frontera, escenarios, optimo_frontera
from .metricas import RESULTADOS, comparar_pares, diagnostico, estadistica, exportar, puntuar


SEMILLAS = tuple(range(42, 47))
CONFIG = ConfiguracionAG(tam_poblacion=10, generaciones=10, elitismo=2,
                         paciencia=11, reparacion="adaptativa")
METRICAS = ("duras", "coste_blando", "preferencias", "equidad_horas", "equidad_noches",
            "equidad_festivos", "cobertura", "segundos")


def genetico(problema, config):
    inicio = perf_counter()
    hitos = []

    def informar(progreso):
        hitos.append(((progreso.incumplimientos_duros, progreso.penalizacion_blanda),
                      perf_counter() - inicio))

    resultado = algoritmo_genetico(problema, config, informar=informar)
    return resultado.evaluacion, hitos, resultado.duracion_segundos


def repetida(problema, config, lotes):
    inicio = perf_counter()
    rng = Random(config.semilla)
    mejor = None
    hitos = []
    for lote in lotes:
        candidatos = generar_poblacion(lote, problema, rng, estrategia=config.reparacion)
        mejor_lote = min((calcular_fitness(c, problema) for c in candidatos), key=lambda e: e.clave)
        if mejor is None or mejor_lote.clave < mejor.clave:
            mejor = mejor_lote
        hitos.append((mejor.clave, perf_counter() - inicio))
    return mejor, hitos, perf_counter() - inicio


def comparar(nombre, problema, semilla, minimo, vacantes_forzadas):
    config = replace(CONFIG, semilla=semilla)
    ag = genetico(problema, config)
    lotes = [config.tam_poblacion] + [config.tam_poblacion - config.elitismo] * (len(ag[1]) - 1)
    construccion = repetida(problema, config, lotes)
    if ag[1][0][0] != construccion[1][0][0]:
        raise RuntimeError("Los métodos deben partir de la misma población")
    for metodo, (evaluacion, hitos, segundos) in (("genetico", ag), ("construccion", construccion)):
        primer_lote = next((i for i, (clave, _) in enumerate(hitos) if clave[0] == 0), None)
        fila = {"escenario": nombre, "semilla": semilla, "metodo": metodo,
                "candidatos": sum(lotes), "duras_g0": hitos[0][0][0],
                "coste_blando_g0": hitos[0][0][1], "cota_inferior_duras": minimo,
                "alcanza_minimo": evaluacion.clave[0] == minimo,
                "primer_lote_factible": primer_lote,
                "candidatos_al_detectar_factible": None if primer_lote is None else sum(lotes[:primer_lote + 1]),
                "segundos_al_detectar_factible": None if primer_lote is None else hitos[primer_lote][1],
                "segundos": segundos, **puntuar(evaluacion, len(problema.puestos))}
        yield {**fila, "vacantes_forzadas": vacantes_forzadas, "diagnostico": diagnostico(evaluacion)}


def resumir(filas):
    grupos = {}
    for fila in filas:
        grupos.setdefault((fila["escenario"], fila["metodo"]), []).append(fila)
    return [
        {"escenario": nombre, "metodo": metodo, "n": len(grupo),
         "tasa_factibilidad": mean(f["duras"] == 0 for f in grupo),
         "tasa_alcanza_cota": mean(f["alcanza_minimo"] for f in grupo),
         **{campo: estadistica([f[campo] for f in grupo]) for campo in METRICAS}}
        for (nombre, metodo), grupo in grupos.items()
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path, default=RESULTADOS)
    args = parser.parse_args()
    filas = []
    instancias = {}
    pares = {}
    for nombre, problema in escenarios():
        forzadas = [t.id for t in problema.puestos if not problema.candidatos_por_turno[t.id]]
        dominio_vacio = {
            t.id: {"competencias": sorted(t.competencias_requeridas),
                   "profesionales_cualificados_ausentes": [
                       e.id for e in problema.enfermeros if t.competencias_requeridas <= e.competencias]}
            for t in problema.turnos if t.id in forzadas}
        instancias[nombre] = {"dias": (problema.fin - problema.inicio).days + 1,
                              "personas": len(problema.enfermeros), "plazas": len(problema.puestos),
                              "dominios_vacios": dominio_vacio}
        optimo = None
        if nombre == "frontera_temporal":
            instancias[nombre]["comprobaciones"] = comprobar_frontera(problema)
            instancias[nombre]["enumeracion"] = optimo_frontera(problema)
            optimo = instancias[nombre]["enumeracion"]["coste_blando_optimo"]
        claves = []
        for semilla in SEMILLAS:
            pareja = list(comparar(nombre, problema, semilla, len(forzadas), forzadas))
            for fila in pareja:
                fila["brecha_optimo_blando"] = (
                    fila["coste_blando"] - optimo if optimo is not None and fila["duras"] == 0 else None)
            claves.append([(fila["duras"], fila["coste_blando"]) for fila in pareja])
            filas.extend(pareja)
        pares[nombre] = comparar_pares(claves)
    exportar(args.salida, "comparacion",
             [{k: v for k, v in fila.items() if k not in ("diagnostico", "vacantes_forzadas")}
              for fila in filas],
             {"python": platform.python_version(), "sistema": platform.platform(),
              "semillas": SEMILLAS, "configuracion": asdict(CONFIG), "instancias": instancias,
              "resumen": resumir(filas), "comparaciones_pareadas": pares, "ejecuciones": filas})


if __name__ == "__main__":
    main()
