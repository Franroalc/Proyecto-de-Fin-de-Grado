def calcular_fitness(individuo, medicos, turnos):
    penalizacion = 0

    # Contador de turnos por médico
    turnos_por_medico = {m.id: 0 for m in medicos}

    for i, medico_id in enumerate(individuo):
        turno = turnos[i]
        medico = medicos[medico_id]

        # Penalizar si trabaja en día no disponible
        if turno.dia in medico.dias_no_disponibles:
            penalizacion += 100

        turnos_por_medico[medico_id] += 1

    # Penalizar exceso de turnos
    for medico in medicos:
        if turnos_por_medico[medico.id] > medico.max_turnos:
            penalizacion += 50 * (turnos_por_medico[medico.id] - medico.max_turnos)

    return penalizacion