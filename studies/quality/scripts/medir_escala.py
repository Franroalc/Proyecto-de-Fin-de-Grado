"""Ejecutar con python -m studies.quality.scripts.medir_escala."""
import csv
from multiprocessing import get_context
import sys
from time import perf_counter

from app.backend import ConfiguracionAG, algoritmo_genetico
from .escala import instancia


def ejecutar(problema, conexion):
    resultado = algoritmo_genetico(problema, ConfiguracionAG(
        tam_poblacion=3, elitismo=1, generaciones=1, semilla=42))
    conexion.send(resultado.evaluacion.clave)
    conexion.close()


def medir(dias: int, personas: int, limite: float) -> tuple:
    """Devuelve la fila de métricas del caso ejecutado en un proceso con plazo."""
    contexto = get_context("spawn")
    problema = instancia(dias, personas)
    lectura, escritura = contexto.Pipe(duplex=False)
    proceso = contexto.Process(target=ejecutar, args=(problema, escritura))
    inicio = perf_counter()
    proceso.start()
    escritura.close()
    proceso.join(limite)
    if proceso.is_alive():
        proceso.terminate()
        proceso.join()
        estado, clave = "limite", ("", "")
    elif proceso.exitcode != 0:
        raise RuntimeError(f"Error en escenario {dias}/{personas}")
    else:
        estado, clave = "completo", lectura.recv()
    lectura.close()
    proceso.close()
    return dias, personas, len(problema.puestos), estado, round(perf_counter()-inicio, 3), *clave


if __name__ == "__main__":
    salida = csv.writer(sys.stdout, lineterminator="\n")
    salida.writerow(("dias", "personas", "plazas", "estado", "segundos", "duras", "coste_blando"))
    for dias in (7, 30, 365):
        for plantilla in (8, 32):
            salida.writerow(medir(dias, plantilla, 300))
