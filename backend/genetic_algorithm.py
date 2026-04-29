from utils import generar_poblacion, seleccion_torneo, cruce, mutacion
from fitness import calcular_fitness

def algoritmo_genetico(medicos, turnos, generaciones=100, tam_poblacion=50):
    num_turnos = len(turnos)
    num_medicos = len(medicos)

    poblacion = generar_poblacion(tam_poblacion, num_turnos, num_medicos)

    for gen in range(generaciones):
        fitnesses = [calcular_fitness(ind, medicos, turnos) for ind in poblacion]

        nueva_poblacion = []

        for _ in range(tam_poblacion):
            p1 = seleccion_torneo(poblacion, fitnesses)
            p2 = seleccion_torneo(poblacion, fitnesses)

            hijo = cruce(p1, p2)
            hijo = mutacion(hijo, num_medicos)

            nueva_poblacion.append(hijo)

        poblacion = nueva_poblacion

    # Mejor solución final
    fitnesses = [calcular_fitness(ind, medicos, turnos) for ind in poblacion]
    mejor = poblacion[fitnesses.index(min(fitnesses))]

    return mejor