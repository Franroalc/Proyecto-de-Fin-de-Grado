"""Hospital sintético con carga, especialización y plantilla ajustadas al repertorio."""
from datetime import date, time, timedelta

from app.backend.domain.models import (AsignacionHistorica, Ausencia, Contrato, Enfermero,
                                       ProblemaPlanificacion, Restricciones, TipoTurno, Turno)


# Días, profesionales y plazas en cada uno de los tres turnos diarios.
CASOS = ((7, 12, 2), (30, 24, 3), (30, 24, 5), (365, 36, 4))
TURNOS = ((TipoTurno.MANANA, time(6)), (TipoTurno.TARDE, time(14)), (TipoTurno.NOCHE, time(22)))


def instancia(dias: int, plantilla: int, cobertura: int) -> ProblemaPlanificacion:
    """Genera cobertura continua y reserva plazas de triaje en mañana y tarde."""
    inicio = date(2026, 1, 5)
    fin = inicio + timedelta(days=dias - 1)
    personas = []
    historial = []
    for i in range(plantilla):
        id_persona = f"E{i + 1:02}"
        competencias = frozenset({"urgencias", "triaje"} if i % 3 == 0 else {"urgencias"})
        contrato = Contrato(max_horas_semanales=40, max_horas_mensuales=168, max_horas_anuales=1800)
        ausencias = tuple(Ausencia(fecha, fecha + timedelta(days=1))
                         for mes in range(0, dias - 1, 30)
                         if (fecha := inicio + timedelta(days=mes + i % 25)) < fin)
        personas.append(Enfermero(id_persona, f"Profesional {i + 1}", contrato,
                                  ausencias, competencias=competencias))
        if i % 6 == 0:
            historial.append(AsignacionHistorica(id_persona, Turno(
                "noche-previa", inicio - timedelta(days=1), TipoTurno.NOCHE, time(22), 8)))

    turnos = []
    for dia in range(dias):
        fecha = inicio + timedelta(days=dia)
        for tipo, hora in TURNOS:
            especializados = max(1, cobertura // 3) if tipo != TipoTurno.NOCHE else 0
            turnos.append(Turno(f"{fecha}-{tipo.value}", fecha, tipo, hora, 8,
                                cobertura - especializados, frozenset({"urgencias"}), festivo=dia % 30 == 6))
            if especializados:
                turnos.append(Turno(f"{fecha}-{tipo.value}-triaje", fecha, tipo, hora, 8,
                                    especializados, frozenset({"urgencias", "triaje"}), festivo=dia % 30 == 6))
    reglas = Restricciones(descanso_tras_noche_horas=24, peso_equidad_noches=4, peso_equidad_festivos=3)
    return ProblemaPlanificacion(inicio, fin, tuple(personas), tuple(turnos), reglas, tuple(historial))
