"""Métricas comunes y exportación de las mediciones."""
import csv
from dataclasses import asdict
import json
from pathlib import Path
from statistics import mean, stdev


RESULTADOS = Path(__file__).resolve().parents[1] / "results"


def puntuar(evaluacion, plazas):
    duras, coste = evaluacion.clave
    vacantes = sum(fallo.codigo == "cobertura" for fallo in evaluacion.incumplimientos)
    return {"duras": duras, "coste_blando": coste, **evaluacion.desglose_blandas,
            "vacantes": vacantes, "cobertura": 1 - vacantes / plazas}


def diagnostico(evaluacion):
    return [asdict(fallo) for fallo in evaluacion.incumplimientos]


def estadistica(valores):
    return {"media": mean(valores), "desviacion_muestral": stdev(valores) if len(valores) > 1 else None,
            "minimo": min(valores), "maximo": max(valores)}


def exportar(carpeta, nombre, filas, informe):
    carpeta.mkdir(parents=True, exist_ok=True)
    with (carpeta / f"{nombre}.csv").open("w", encoding="utf-8", newline="") as archivo:
        salida = csv.DictWriter(archivo, fieldnames=list(dict.fromkeys(
            campo for fila in filas for campo in fila)), lineterminator="\n")
        salida.writeheader()
        salida.writerows(filas)
    (carpeta / f"{nombre}.json").write_text(
        json.dumps(informe, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
