"""Ejecuta el AG de producción en workers aislados y conserva cada medición."""

import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
from datetime import datetime
import csv
import hashlib
import json
import os
from pathlib import Path
from random import Random
from statistics import mean, stdev
import subprocess
import sys
from time import perf_counter, perf_counter_ns, process_time, thread_time_ns
from unittest.mock import patch

from app.backend.algorithm import genetic_algorithm as ag, incremental, operators
from app.backend.domain import fitness, models
from .escenarios import ESCENARIOS, crear_escenario, verificar_escenario
from .recursos import MAX_FASE, MAX_SEGUNDOS, LimiteProceso, asegurar_memoria, entorno


RAIZ = Path(__file__).resolve().parents[2]
SEMILLAS = (42, 43, 44, 45, 46)
METRICAS = (
    "pared_s", "ag_s", "cpu_s", "pico_mib", "inicializacion_s", "generacion_media_s",
    "fitness_llamadas", "fitness_reparacion_llamadas", "fitness_max_ms", "fitness_media_ms",
    "duras", "blandas_coste", "cobertura_pct", "preferencias_incumplidas",
    "preferencias_cumplidas_pct", "preferencias_unidades_pct", "blandas_componentes_activos",
    "generaciones_ejecutadas", "generacion_ultima_mejora", "generaciones_sin_mejora",
    "generacion_paciencia",
)


class MedidorFitness:
    def __init__(self):
        self.datos = defaultdict(Counter)
        self.oraculo = fitness.calcular_fitness

    def medir(self, origen):
        def evaluar(individuo, problema):
            inicio = perf_counter_ns()
            resultado = self.oraculo(individuo, problema)
            tiempo = perf_counter_ns() - inicio
            datos = self.datos[origen]
            datos["llamadas"] += 1
            datos["total_ns"] += tiempo
            if tiempo > datos["max_ns"]:
                datos["max_ns"] = tiempo
                datos["plazas_cubiertas_en_max"] = len(individuo) - individuo.count(None)
            return resultado
        return evaluar


def calidad(cromosoma, evaluacion, problema):
    asignados = {e.id: [] for e in problema.enfermeros}
    for asignacion in problema.historial:
        asignados[asignacion.enfermero_id].append(asignacion.turno)
    for id_, turno in zip(cromosoma, problema.puestos):
        if id_ is not None:
            asignados[id_].append(turno)
    incumplidas = total = 0
    peso_incumplido = peso_total = 0.0
    for enfermero in problema.enfermeros:
        for preferencia in enfermero.preferencias:
            if problema.inicio <= preferencia.fecha <= problema.fin:
                total += 1
                peso_total += preferencia.peso
                if preferencia.tipo.value not in fitness.estado_dia(asignados[enfermero.id], preferencia.fecha):
                    incumplidas += 1
                    peso_incumplido += preferencia.peso
    blandas = evaluacion.desglose_blandas
    return {
        "mejor_fitness": evaluacion.clave,
        "duras": len(evaluacion.incumplimientos),
        "duras_por_codigo": dict(Counter(fallo.codigo for fallo in evaluacion.incumplimientos)),
        "cobertura_pct": 100 * (1 - cromosoma.count(None) / len(cromosoma)),
        "blandas_coste": evaluacion.penalizacion_blanda,
        "blandas_desglose": blandas,
        "blandas_componentes_activos": sum(valor > 0 for valor in blandas.values()),
        "preferencias_incumplidas": incumplidas, "preferencias_total": total,
        "preferencias_cumplidas_pct": 100 * (1 - incumplidas / total) if total else None,
        "preferencias_unidades_pct": 100 * (1 - peso_incumplido / peso_total) if peso_total else None,
    }


def emitir(tipo, datos):
    print(json.dumps({"tipo": tipo, "datos": datos}, ensure_ascii=False), flush=True)


def configuracion(caso):
    return ag.ConfiguracionAG(tam_poblacion=caso["poblacion"], elitismo=1,
                              generaciones=caso["generaciones"], semilla=caso["semilla"],
                              tam_torneo=caso.get("torneo", 3), reparacion=caso.get("reparacion", "adaptativa"))


def medir_ag(problema, caso):
    config = configuracion(caso)
    historial = []
    medidor = MedidorFitness()

    def informar(progreso):
        ahora = perf_counter()
        anterior = historial[-1]["acumulado_s"] if historial else 0.0
        registro = {"generacion": progreso.generacion,
                    "fitness": [progreso.incumplimientos_duros, progreso.penalizacion_blanda],
                    "acumulado_s": ahora - inicio}
        registro["intervalo_s"] = registro["acumulado_s"] - anterior
        historial.append(registro)
        emitir("progreso", registro)

    with (patch.object(ag, "calcular_fitness", medidor.medir("poblacion")),
          patch.object(fitness, "calcular_fitness", medidor.medir("reparacion"))):
        inicio = perf_counter()
        cpu_inicio = process_time()
        resultado = ag.algoritmo_genetico(problema, config, informar=informar)
        cpu = process_time() - cpu_inicio
    mejor = list(resultado.evaluacion.clave)
    ultima = next(g["generacion"] for g in historial if g["fitness"] == mejor)
    ejecutadas = historial[-1]["generacion"]
    sin_mejora = ejecutadas - ultima
    parada = ("fitness_cero" if mejor == [0, 0] else
              "paciencia" if sin_mejora >= config.paciencia else "tope_generaciones")
    origen, mayor = max(medidor.datos.items(), key=lambda entrada: entrada[1]["max_ns"])
    llamadas = sum(datos["llamadas"] for datos in medidor.datos.values())
    return {
        "configuracion": asdict(config),
        "ag_s": resultado.duracion_segundos, "cpu_s": cpu,
        "inicializacion_s": historial[0]["intervalo_s"],
        "generacion_media_s": mean(g["intervalo_s"] for g in historial[1:]) if ejecutadas else None,
        "generaciones_ejecutadas": ejecutadas, "motivo_parada": parada,
        "generacion_ultima_mejora": ultima, "generaciones_sin_mejora": sin_mejora,
        "generacion_paciencia": ejecutadas if parada == "paciencia" else None,
        "fitness_llamadas": llamadas,
        "fitness_reparacion_llamadas": medidor.datos["reparacion"]["llamadas"],
        "fitness_media_ms": sum(d["total_ns"] for d in medidor.datos.values()) / llamadas / 1e6,
        "fitness_max_ms": mayor["max_ns"] / 1e6, "fitness_max_origen": origen,
        "fitness_por_origen": dict(medidor.datos),
        **calidad(resultado.cromosoma, resultado.evaluacion, problema),
    }


def perfilar(problema, caso, archivo):
    import cProfile
    import pstats

    reloj = caso.get("reloj", "pared")
    perfil = (cProfile.Profile(timer=thread_time_ns, timeunit=1e-9)
              if reloj == "cpu" else cProfile.Profile())
    config = configuracion(caso)
    inicio = perf_counter()
    cpu_inicio = process_time()
    if caso["tipo"] == "perfil_reparacion":
        cromosoma = perfil.runcall(
            operators.reparar, (None,) * len(problema.puestos), problema, Random(config.semilla),
        )
    else:
        cromosoma = perfil.runcall(ag.algoritmo_genetico, problema, config).cromosoma
    cpu = process_time() - cpu_inicio
    pared = perf_counter() - inicio
    perfil.dump_stats(str(archivo))
    estadisticas = pstats.Stats(perfil)
    funciones = []
    for (ruta, linea, nombre), (primitivas, llamadas, propio, acumulado, _) in estadisticas.stats.items():
        archivo_fuente = Path(ruta)
        if archivo_fuente.is_absolute():
            ruta = (archivo_fuente.relative_to(RAIZ).as_posix()
                    if archivo_fuente.is_relative_to(RAIZ) else archivo_fuente.name)
        funciones.append({
            "funcion": nombre, "archivo": ruta, "linea": linea, "llamadas": llamadas,
            "llamadas_primitivas": primitivas, "propio_s": propio, "acumulado_s": acumulado,
            "propio_pct": 100 * propio / estadisticas.total_tt,
            "acumulado_pct": 100 * acumulado / estadisticas.total_tt,
        })
    return {
        "configuracion": asdict(config) if caso["tipo"] == "perfil_ag" else None,
        "perfil_archivo": archivo.name, "perfil_reloj": reloj,
        "ag_s": pared, "cpu_s": cpu, "perfil_total_s": estadisticas.total_tt,
        "perfil_funciones": sorted(funciones, key=lambda f: -f["propio_s"]),
        "mejor_fitness": fitness.calcular_fitness(cromosoma, problema).clave,
    }


def worker(caso, archivo):
    limite = LimiteProceso()
    try:
        problema, _ = crear_escenario(caso["escenario"])
        datos = (medir_ag(problema, caso) if caso["tipo"] == "ag"
                 else perfilar(problema, caso, archivo))
        emitir("resultado", {**datos, "pico_mib": limite.pico_mib()})
    finally:
        limite.cerrar()


def casos_piloto(fase):
    opciones = [("S", 3, 4, 20)] if fase == "piloto-s" else [("M", 2, 1, 40), ("L", 2, 0, 90)]
    return [{"escenario": escenario, "tipo": "ag", "semilla": 41, "poblacion": poblacion,
             "generaciones": generaciones, "timeout_s": timeout}
            for escenario, poblacion, generaciones, timeout in opciones]


def leer_plan(archivo, fase):
    plan = json.loads(archivo.read_text(encoding="utf-8"))
    if fase == "perfil":
        return plan["perfiles"]
    return [
        {"escenario": escenario, "tipo": "ag", "semilla": semilla, **plan["bateria"][escenario]}
        for semilla in plan.get("semillas", SEMILLAS) for escenario in ESCENARIOS
    ]


def ejecutar_caso(caso, limite, salida):
    asegurar_memoria()
    if not 0 < caso["timeout_s"] <= MAX_SEGUNDOS:
        raise ValueError(f"Timeout fuera de 0–{MAX_SEGUNDOS} s")
    archivo = salida / f"{caso['escenario']}_{caso['tipo']}_{caso['semilla']}_{caso.get('reloj', 'pared')}.prof"
    inicio = perf_counter()
    env = {**os.environ, "PYTHONHASHSEED": "0"}
    with subprocess.Popen(
        [sys.executable, "-X", "utf8", "-m", "studies.performance.medir", "--worker",
         json.dumps(caso), str(archivo)],
        cwd=RAIZ, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, encoding="utf-8", creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS,
    ) as proceso:
        restante = min(inicio + caso["timeout_s"], limite) - perf_counter()
        estado = "completo"
        try:
            stdout, stderr = proceso.communicate(timeout=max(0, restante))
        except subprocess.TimeoutExpired:
            proceso.kill()
            stdout, stderr = proceso.communicate()
            estado = "timeout"
        except BaseException:
            proceso.kill()
            proceso.communicate()
            raise
        if estado == "completo" and proceso.returncode:
            estado = "error"
    datos = {**caso, "pared_s": perf_counter() - inicio, "estado": estado,
             "timeout_aplicado_s": max(0, restante), "historial": []}
    lineas = stdout.splitlines()
    for i, linea in enumerate(lineas):
        try:
            mensaje = json.loads(linea)
        except json.JSONDecodeError:
            if estado == "timeout" and i == len(lineas) - 1 and not stdout.endswith("\n"):
                break
            raise
        if mensaje["tipo"] == "progreso":
            datos["historial"].append(mensaje["datos"])
        if mensaje["tipo"] == "resultado" and estado == "completo":
            datos.update(mensaje["datos"])
    if estado == "completo" and "pico_mib" not in datos:
        datos["estado"] = "error"
        stderr += "\nEl worker no devolvió un resultado final."
    if stderr:
        datos["stderr"] = stderr
    return datos


def resumir(ejecuciones):
    resumen = {}
    for escenario in ESCENARIOS:
        filas = [f for f in ejecuciones if f["escenario"] == escenario and f["tipo"] == "ag"]
        completas = [f for f in filas if f["estado"] == "completo"]
        if not filas:
            continue
        datos = {
            "estados": dict(Counter(f["estado"] for f in filas)),
            "factibles": sum(f["duras"] == 0 for f in completas),
            "motivo_parada": dict(Counter(f["motivo_parada"] for f in completas)),
            "mejor_fitness": min((f["mejor_fitness"] for f in completas), default=None),
        }
        for metrica in METRICAS:
            valores = [f[metrica] for f in completas if f.get(metrica) is not None]
            if valores:
                datos[metrica] = {"n": len(valores), "media": mean(valores),
                                  "de_muestral": stdev(valores) if len(valores) > 1 else None,
                                  "min": min(valores), "max": max(valores)}
        resumen[escenario] = datos
    return resumen


def guardar(registro, salida):
    json_temporal = salida / "resultados.json.tmp"
    json_temporal.write_text(json.dumps(registro, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                             encoding="utf-8")
    json_temporal.replace(salida / "resultados.json")
    columnas = ("escenario", "tipo", "semilla", "poblacion", "torneo", "generaciones", "timeout_s",
                "timeout_aplicado_s", "estado", "motivo_parada", "perfil_reloj",
                "fitness_max_origen", "duras_por_codigo", "blandas_desglose", *METRICAS)
    with (salida / "resultados.csv.tmp").open("w", newline="", encoding="utf-8") as stream:
        escritor = csv.DictWriter(stream, fieldnames=columnas)
        escritor.writeheader()
        for fila in registro["ejecuciones"]:
            escritor.writerow({columna: json.dumps(fila[columna], ensure_ascii=False)
                               if isinstance(fila.get(columna), dict) else fila.get(columna)
                               for columna in columnas})
    (salida / "resultados.csv.tmp").replace(salida / "resultados.csv")


def huellas():
    archivos = sorted((RAIZ / "studies" / "performance").glob("*.py"))
    archivos += [Path(modulo.__file__).resolve() for modulo in (ag, operators, incremental, models, fitness)]
    return {ruta.relative_to(RAIZ).as_posix(): hashlib.sha256(ruta.read_bytes()).hexdigest()
            for ruta in archivos}


def ejecutar(fase, salida, presupuesto, plan):
    casos = casos_piloto(fase) if fase.startswith("piloto") else leer_plan(plan, fase)
    salida.mkdir(parents=True, exist_ok=False)
    inicio = perf_counter()
    registro = {
        "version_formato": 1, "fase": fase,
        "inicio": datetime.now().astimezone().isoformat(timespec="seconds"),
        "presupuesto_s": presupuesto, "entorno": entorno(), "huellas_sha256": huellas(),
        "escenarios": {nombre: verificar_escenario(nombre) for nombre in ESCENARIOS},
        "casos_planificados": casos, "ejecuciones": [],
    }
    for caso in casos:
        if perf_counter() >= inicio + presupuesto:
            registro["ejecuciones"].append({**caso, "estado": "presupuesto_agotado"})
        else:
            resultado = ejecutar_caso(caso, inicio + presupuesto, salida)
            registro["ejecuciones"].append(resultado)
            print(f"{caso['escenario']} {caso['tipo']} {caso['semilla']}: "
                  f"{resultado['estado']} {resultado['pared_s']:.2f} s "
                  f"fitness={resultado.get('mejor_fitness')}", flush=True)
        registro["resumen"] = resumir(registro["ejecuciones"])
        registro["fase_pared_s"] = perf_counter() - inicio
        guardar(registro, salida)
    return 0 if all(f["estado"] == "completo" for f in registro["ejecuciones"]) else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fase", choices=("piloto-s", "piloto-escala", "bateria", "perfil"))
    parser.add_argument("--salida", type=Path)
    parser.add_argument("--presupuesto", type=int, default=MAX_FASE)
    parser.add_argument("--plan", type=Path, default=RAIZ / "studies" / "performance" / "plan.json")
    parser.add_argument("--worker", nargs=2, metavar=("CASO", "PERFIL"), help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        caso, archivo = args.worker
        worker(json.loads(caso), Path(archivo))
        return 0
    if args.fase is None or args.salida is None:
        parser.error("Se requieren --fase y --salida.")
    if not 0 < args.presupuesto <= MAX_FASE:
        parser.error(f"--presupuesto debe estar entre 1 y {MAX_FASE} segundos.")
    return ejecutar(args.fase, args.salida.resolve(), args.presupuesto, args.plan)


if __name__ == "__main__":
    raise SystemExit(main())
