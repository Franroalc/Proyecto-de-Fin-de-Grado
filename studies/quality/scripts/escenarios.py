"""Variantes sintéticas de la semana de demostración."""
from collections.abc import Iterator
from copy import deepcopy
import json
from pathlib import Path

from app.backend.domain.models import ProblemaPlanificacion
from app.backend.io.serialization import cargar_problema, problema_desde_dict


def escenarios_exigentes() -> Iterator[tuple[str, ProblemaPlanificacion]]:
    """Carga los tres problemas archivados de urgencias y UCI."""
    carpeta = Path(__file__).resolve().parents[1] / "scenarios" / "json"
    for nombre in ("urgencias_fin_de_semana", "uci_con_refuerzo", "uci_con_baja"):
        yield nombre, cargar_problema(carpeta / f"{nombre}.json")


def escenarios() -> Iterator[tuple[str, ProblemaPlanificacion]]:
    """Genera la semana base y sus variantes con triaje y plantilla insuficiente."""
    ruta = Path(__file__).resolve().parents[3] / "examples" / "urgencias_semana.json"
    base = json.loads(ruta.read_text(encoding="utf-8"))
    yield "base", problema_desde_dict(base)

    especial = deepcopy(base)
    for persona in especial["enfermeros"][:4]:
        persona["competencias"].append("triaje")
    for turno in especial["turnos"]:
        if turno["tipo"] == "M":
            turno["competencias_requeridas"].append("triaje")
            turno["cobertura_minima"] = 2
        turno["festivo"] = turno["fecha"] == especial["fin"]
    yield "triaje_y_festivo", problema_desde_dict(especial)

    escaso = deepcopy(especial)
    escaso["enfermeros"] = escaso["enfermeros"][:3]
    yield "plantilla_insuficiente", problema_desde_dict(escaso)
