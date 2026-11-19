"""Ejecutar desde la raíz con python -m experimentos.evaluar."""
import csv
import sys
from random import Random
from time import perf_counter

from app.backend.fitness import calcular_fitness
from app.backend.genetic_algorithm import ConfiguracionAG, algoritmo_genetico
from app.backend.utils import generar_poblacion
from .escenarios import escenarios


def main():
    salida = csv.writer(sys.stdout, lineterminator="\n")
    salida.writerow(("escenario", "semilla", "metodo", "construcciones", "duras", "coste_blando", "segundos"))
    for nombre, problema in escenarios():
        for semilla in range(42, 47):
            config = ConfiguracionAG(tam_poblacion=10, generaciones=10, semilla=semilla)
            resultado = algoritmo_genetico(problema, config)
            generaciones = resultado.historial[-1].generacion
            presupuesto = config.tam_poblacion + generaciones * (config.tam_poblacion - config.elitismo)
            salida.writerow((nombre, semilla, "genetico", presupuesto,
                             *resultado.evaluacion.clave, round(resultado.duracion_segundos, 4)))
            inicio = perf_counter()
            candidatos = generar_poblacion(presupuesto, problema, Random(semilla))
            mejor = min(calcular_fitness(c, problema).clave for c in candidatos)
            salida.writerow((nombre, semilla, "construccion", presupuesto,
                             *mejor, round(perf_counter() - inicio, 4)))


if __name__ == "__main__":
    main()
