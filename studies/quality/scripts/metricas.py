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


def comparar_pares(pares):
    """Compara claves del AG y la referencia, omitiendo pares sin resultado."""
    evaluables = [(ag, base) for ag, base in pares if ag is not None and base is not None]
    diferencias = [ag[1] - base[1] for ag, base in evaluables if ag[0] == base[0]]
    return {"pares_evaluables": len(evaluables), "victorias_ag": sum(ag < base for ag, base in evaluables),
            "empates": sum(ag == base for ag, base in evaluables),
            "victorias_construccion": sum(ag > base for ag, base in evaluables),
            "pares_con_igual_h": len(diferencias),
            "delta_b_ag_menos_construccion": estadistica(diferencias) if diferencias else None}


def exportar(carpeta, nombre, filas, informe):
    carpeta.mkdir(parents=True, exist_ok=True)
    with (carpeta / f"{nombre}.csv").open("w", encoding="utf-8", newline="") as archivo:
        salida = csv.DictWriter(archivo, fieldnames=list(dict.fromkeys(
            campo for fila in filas for campo in fila)), lineterminator="\n")
        salida.writeheader()
        salida.writerows(filas)
    (carpeta / f"{nombre}.json").write_text(
        json.dumps(informe, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
