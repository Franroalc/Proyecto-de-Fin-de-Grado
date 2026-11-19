"""Variantes sintéticas de la semana de demostración."""
import json
from copy import deepcopy
from pathlib import Path

from app.backend.serialization import problema_desde_dict


def escenarios():
    ruta = Path(__file__).resolve().parents[1] / "examples/urgencias_semana.json"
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
