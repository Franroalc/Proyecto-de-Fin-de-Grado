"""Compara cobertura por construcción y calidad a tiempo fijo en las instancias UCI."""

import argparse
import json
from pathlib import Path
from random import Random
from time import perf_counter
from unittest.mock import patch

from app.backend.algorithm import genetic_algorithm as ag, operators
from app.backend.domain.fitness import calcular_fitness
from studies.quality.scripts.escenarios import escenarios_exigentes
from .medir import calidad


def a_tiempo_fijo(problema, semilla, metodo, segundos):
    reparar = operators.reparar
    vacio = (None,) * len(problema.puestos)
    mejor = None
    primera = None
    construcciones = 0
    rng = Random(semilla)
    inicio = perf_counter()
    def comprobar():
        if perf_counter() - inicio >= segundos:
            raise TimeoutError

    def construir(*args, **kwargs):
        nonlocal construcciones
        cromosoma = reparar(*args, **kwargs)
        comprobar()
        construcciones += 1
        return cromosoma

    def puntuar(genes, p):
        nonlocal mejor, primera
        ev = calcular_fitness(genes, p)
        comprobar()
        if primera is None and ev.factible:
            primera = perf_counter() - inicio
        if mejor is None or ev.clave < mejor[1].clave:
            mejor = (genes, ev)
        return ev

    with (patch.object(operators, "reparar", construir), patch.object(ag, "reparar", construir),
          patch.object(ag, "calcular_fitness", puntuar)):
        try:
            while True:
                comprobar()
                if metodo == "construccion":
                    puntuar(construir(vacio, problema, rng, comprobar), problema)
                else:
                    config = ag.ConfiguracionAG(tam_poblacion=4, elitismo=1, generaciones=10, semilla=semilla)
                    ag.algoritmo_genetico(problema, config, comprobar=comprobar)
                    semilla = rng.getrandbits(32)
        except TimeoutError:
            pass
    datos = calidad(*mejor, problema) if mejor else {}
    return dict(metodo=metodo, presupuesto_s=segundos, construcciones=construcciones,
                primera_factible_s=primera, **datos)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path, required=True)
    parser.add_argument("--segundos", type=float, default=1.)
    args = parser.parse_args()
    if args.segundos <= 0:
        parser.error("El presupuesto debe ser positivo")
    filas = []
    for nombre, p in escenarios_exigentes():
        if not nombre.startswith("uci_"):
            continue
        for semilla in range(42, 47):
            for estrategia in ("aleatoria", "adaptativa", "mrv"):
                inicio = perf_counter()
                genes = operators.reparar((None,) * len(p.puestos), p, Random(semilla), estrategia=estrategia)
                ev = calcular_fitness(genes, p)
                filas.append(dict(escenario=nombre, semilla=semilla, metodo=estrategia,
                                  duracion_s=perf_counter()-inicio, **calidad(genes, ev, p)))
            for metodo in (("genetico", "construccion") if semilla % 2 else ("construccion", "genetico")):
                filas.append(dict(escenario=nombre, semilla=semilla, **a_tiempo_fijo(p, semilla, metodo, args.segundos)))
    with args.salida.open("x", encoding="utf-8") as salida:
        json.dump(filas, salida, indent=2, ensure_ascii=False)
        salida.write("\n")


if __name__ == "__main__":
    main()
