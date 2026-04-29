from models import Medico, Turno
from genetic_algorithm import algoritmo_genetico

# Crear médicos
medicos = [
    Medico(0, "A", 5, [0]),
    Medico(1, "B", 5, []),
    Medico(2, "C", 5, [2])
]

# Crear turnos (7 días, 1 turno/día)
turnos = [Turno(dia=i, tipo="mañana") for i in range(7)]

# Ejecutar GA
mejor_solucion = algoritmo_genetico(medicos, turnos)

print("Mejor solución:", mejor_solucion)