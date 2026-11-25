"""Adaptadores JSON; el dominio y el optimizador no dependen de archivos."""

from dataclasses import asdict
from datetime import date, time, timedelta
import json
from pathlib import Path

from ..algorithm.genetic_algorithm import ResultadoAG
from ..domain.fitness import estado_dia
from ..domain.models import (AsignacionHistorica, Ausencia, Contrato, Enfermero, MotivoAusencia,
                             Preferencia, ProblemaPlanificacion, Restricciones, TipoTurno, Turno)


def _campos(datos: dict, permitidos: set[str], contexto: str) -> None:
    if not isinstance(datos, dict):
        raise ValueError(f"{contexto} debe ser un objeto JSON")
    desconocidos = datos.keys() - permitidos
    if desconocidos:
        raise ValueError(f"Campos desconocidos en {contexto}: {sorted(desconocidos)}")


def _competencias(datos) -> frozenset[str]:
    if not isinstance(datos, list) or any(not isinstance(c, str) or not c.strip() for c in datos):
        raise ValueError("Las competencias deben ser una lista de textos no vacíos")
    return frozenset(datos)


def _turno(datos: dict) -> Turno:
    _campos(datos, set(Turno.__dataclass_fields__), "turno")
    valores = dict(datos)
    valores["fecha"] = date.fromisoformat(valores["fecha"])
    valores["tipo"] = TipoTurno(valores["tipo"])
    valores["hora_inicio"] = time.fromisoformat(valores["hora_inicio"])
    valores["competencias_requeridas"] = _competencias(valores.get("competencias_requeridas", []))
    for nombre in ("cuenta_como_noche", "festivo"):
        if nombre in valores and type(valores[nombre]) is not bool:
            raise ValueError(f"{nombre} debe ser booleano")
    return Turno(**valores)


def problema_desde_dict(datos: dict) -> ProblemaPlanificacion:
    """Convierte un objeto JSON de entrada en un problema de planificación validado."""
    _campos(datos, set(ProblemaPlanificacion.__dataclass_fields__), "problema")
    enfermeros = []
    for entrada in datos["enfermeros"]:
        _campos(entrada, set(Enfermero.__dataclass_fields__), "enfermero")
        ausencias = []
        for a in entrada.get("ausencias", []):
            _campos(a, set(Ausencia.__dataclass_fields__), "ausencia")
            ausencias.append(Ausencia(date.fromisoformat(a["inicio"]), date.fromisoformat(a["fin"]), MotivoAusencia(a.get("motivo", "no_disponible"))))
        preferencias = []
        for p in entrada.get("preferencias", []):
            _campos(p, set(Preferencia.__dataclass_fields__), "preferencia")
            preferencias.append(Preferencia(date.fromisoformat(p["fecha"]), TipoTurno(p["tipo"]), p.get("peso", 1)))
        enfermeros.append(Enfermero(entrada["id"], entrada["nombre"], Contrato(**entrada.get("contrato", {})),
                                   tuple(ausencias), tuple(preferencias), _competencias(entrada.get("competencias", []))))
    historial = []
    for a in datos.get("historial", []):
        _campos(a, {"enfermero_id", "turno"}, "historial")
        historial.append(AsignacionHistorica(a["enfermero_id"], _turno(a["turno"])))
    return ProblemaPlanificacion(date.fromisoformat(datos["inicio"]), date.fromisoformat(datos["fin"]),
                                tuple(enfermeros), tuple(_turno(t) for t in datos["turnos"]),
                                Restricciones(**datos.get("restricciones", {})), tuple(historial))


def cargar_problema(ruta: str | Path) -> ProblemaPlanificacion:
    """Lee una instancia desde un archivo JSON UTF-8, con BOM opcional."""
    return problema_desde_dict(json.loads(Path(ruta).read_text(encoding="utf-8-sig")))


def resultado_a_dict(resultado: ResultadoAG, problema: ProblemaPlanificacion) -> dict:
    """Construye el resultado JSON con asignaciones, calendario, diagnóstico y evolución."""
    asignaciones = []
    por_enfermero = {e.id: [] for e in problema.enfermeros}
    for puesto, (id_, turno) in enumerate(zip(resultado.cromosoma, problema.puestos)):
        asignaciones.append({"puesto": puesto, "turno_id": turno.id, "enfermero_id": id_,
                             "inicio": turno.inicio.isoformat(), "fin": turno.fin.isoformat(), "tipo": turno.tipo.value})
        if id_ is not None:
            por_enfermero[id_].append(turno)
    dias = [problema.inicio + timedelta(days=i) for i in range((problema.fin - problema.inicio).days + 1)]
    return {"version_esquema": 1,
            "estado": "factible" if resultado.evaluacion.factible else "sin_solucion_factible_encontrada",
            "factible": resultado.evaluacion.factible,
            "horizonte": {"inicio": problema.inicio.isoformat(), "fin": problema.fin.isoformat()},
            "configuracion": asdict(resultado.configuracion),
            "restricciones": asdict(problema.restricciones),
            "evaluacion": asdict(resultado.evaluacion),
            "duracion_segundos": resultado.duracion_segundos,
            "generaciones_ejecutadas": resultado.historial[-1].generacion,
            "evolucion": [asdict(p) for p in resultado.historial],
            "asignaciones": asignaciones,
            "calendario": [{"enfermero_id": e.id, "nombre": e.nombre,
                            "dias": {d.isoformat(): estado_dia(por_enfermero[e.id], d) for d in dias}}
                           for e in problema.enfermeros]}


def guardar_resultado(ruta: str | Path, resultado: ResultadoAG, problema: ProblemaPlanificacion) -> None:
    """Escribe el resultado en JSON UTF-8 y crea los directorios de salida necesarios."""
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(resultado_a_dict(resultado, problema), ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
