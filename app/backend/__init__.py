"""Núcleo independiente de la futura API y de la interfaz React."""

from .genetic_algorithm import ConfiguracionAG, ResultadoAG, algoritmo_genetico
from .models import Enfermero, ProblemaPlanificacion, Restricciones, Turno

__all__ = ["ConfiguracionAG", "ResultadoAG", "algoritmo_genetico", "Enfermero", "ProblemaPlanificacion", "Restricciones", "Turno"]
