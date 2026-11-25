"""Escenarios de escala con demanda diaria constante y datos ficticios."""
from copy import deepcopy
from datetime import date, timedelta
import json
from pathlib import Path

from app.backend.domain.models import ProblemaPlanificacion
from app.backend.io.serialization import problema_desde_dict


def instancia(dias: int, plantilla: int) -> ProblemaPlanificacion:
    """Amplía la semana ficticia a los días y al tamaño de plantilla indicados."""
    ejemplo = Path(__file__).resolve().parents[3] / "examples" / "urgencias_semana.json"
    datos = json.loads(ejemplo.read_text(encoding="utf-8"))
    inicio = date.fromisoformat(datos["inicio"])
    datos["fin"] = (inicio + timedelta(days=dias - 1)).isoformat()
    personas = []
    for i in range(plantilla):
        persona = deepcopy(datos["enfermeros"][i % 8])
        persona.update(id=f"E{i}", nombre=f"Profesional {i + 1}")
        if i % 2 == 0:
            persona["competencias"].append("triaje")
        personas.append(persona)
    datos["enfermeros"] = personas
    modelos = datos["turnos"][:3]
    turnos = []
    for dia in range(dias):
        fecha = (inicio + timedelta(days=dia)).isoformat()
        for modelo in modelos:
            turno = deepcopy(modelo)
            if turno["tipo"] == "M" and dia % 7 == 6:
                turno.update(tipo="G12", duracion_horas=12,
                             competencias_requeridas=["urgencias", "triaje"])
            turno.update(id=f"{fecha}-{turno['tipo']}", fecha=fecha, festivo=dia % 30 == 6)
            turnos.append(turno)
    datos["turnos"] = turnos
    noche = deepcopy(modelos[2])
    noche.update(id="noche-previa", fecha=(inicio - timedelta(days=1)).isoformat())
    datos["historial"] = [{"enfermero_id": "E1", "turno": noche}]
    return problema_desde_dict(datos)
