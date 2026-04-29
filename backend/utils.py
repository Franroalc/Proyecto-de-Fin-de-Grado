import random

def generar_individuo(num_turnos, num_medicos):
    return [random.randint(0, num_medicos - 1) for _ in range(num_turnos)]

def generar_poblacion(tamano, num_turnos, num_medicos):
    return [generar_individuo(num_turnos, num_medicos) for _ in range(tamano)]

def seleccion_torneo(poblacion, fitnesses, k=3):
    seleccionados = random.sample(list(zip(poblacion, fitnesses)), k)
    seleccionados.sort(key=lambda x: x[1])
    return seleccionados[0][0]

def cruce(padre1, padre2):
    punto = random.randint(1, len(padre1) - 1)
    hijo = padre1[:punto] + padre2[punto:]
    return hijo

def mutacion(individuo, num_medicos, prob=0.1):
    for i in range(len(individuo)):
        if random.random() < prob:
            individuo[i] = random.randint(0, num_medicos - 1)
    return individuo