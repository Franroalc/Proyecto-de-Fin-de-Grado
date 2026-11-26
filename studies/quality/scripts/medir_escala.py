"""Mide la escalabilidad del motor adaptativo con un plazo por ejecución."""
import argparse
from dataclasses import asdict, replace
from multiprocessing import get_context
from pathlib import Path
import platform
from time import perf_counter

from app.backend import ConfiguracionAG, algoritmo_genetico
from .escala import CASOS, instancia
from .metricas import RESULTADOS, exportar, puntuar


CONFIG = ConfiguracionAG(tam_poblacion=3, elitismo=1, generaciones=1, reparacion="adaptativa")
SEMILLAS = (42, 43, 44)


def ejecutar(dias, personas, cobertura, semilla, conexion):
    with conexion:
        problema = instancia(dias, personas, cobertura)
        resultado = algoritmo_genetico(problema, replace(CONFIG, semilla=semilla))
        examen = puntuar(resultado.evaluacion, len(problema.puestos))
        conexion.send({"segundos_motor": resultado.duracion_segundos, **examen})


def medir(dias, personas, cobertura, semilla, limite):
    contexto = get_context("spawn")
    lectura, escritura = contexto.Pipe(duplex=False)
    proceso = contexto.Process(target=ejecutar, args=(dias, personas, cobertura, semilla, escritura))
    with lectura, escritura:
        inicio = perf_counter()
        proceso.start()
        try:
            escritura.close()
            if lectura.poll(max(0, limite - (perf_counter() - inicio))):
                try:
                    datos = lectura.recv()
                except EOFError as exc:
                    raise RuntimeError(
                        f"Sin resultado para {dias} días, {personas} personas, semilla {semilla}") from exc
                estado = "completo"
            else:
                proceso.terminate()
                datos = {}
                estado = "limite"
            proceso.join()
            if estado == "completo" and proceso.exitcode != 0:
                raise RuntimeError(f"Falló el proceso para {dias} días, {personas} personas, semilla {semilla}")
        finally:
            if proceso.is_alive():
                proceso.terminate()
                proceso.join()
            proceso.close()
    plazas_dia = 3 * cobertura
    return {"dias": dias, "personas": personas, "semilla": semilla, "plazas_dia": plazas_dia,
            "plazas": dias * plazas_dia, "estado": estado,
            "segundos_pared": perf_counter() - inicio, **datos}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path, default=RESULTADOS)
    args = parser.parse_args()
    limite = 300
    filas = []
    for dias, personas, cobertura in CASOS:
        for semilla in SEMILLAS:
            fila = medir(dias, personas, cobertura, semilla, limite)
            filas.append(fila)
            print(f"{dias} días, {fila['plazas_dia']} plazas/día, semilla {semilla}: "
                  f"{fila['estado']} en {fila['segundos_pared']:.2f} s",
                  flush=True)
    exportar(args.salida, "escala", filas, {"python": platform.python_version(), "sistema": platform.platform(),
                                           "limite_segundos_pared": limite, "semillas": SEMILLAS,
                                           "configuracion": asdict(CONFIG), "ejecuciones": filas})


if __name__ == "__main__":
    main()
