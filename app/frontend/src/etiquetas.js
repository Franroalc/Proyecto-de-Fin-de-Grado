export const nombres = {
  fraccion_jornada: 'Proporción de jornada (1 = completa, 0,5 = media)',
  max_horas_semanales: 'Máximo de horas por semana',
  max_horas_mensuales: 'Máximo de horas por mes',
  max_horas_anuales: 'Máximo de horas por año',
  max_turnos_periodo: 'Máximo de turnos en el periodo',
  descanso_minimo_horas: 'Descanso mínimo entre turnos (horas)',
  descanso_tras_noche_horas: 'Descanso después de una noche (horas)',
  descanso_tras_guardia_24_horas: 'Descanso después de una guardia de 24 h (horas)',
  max_noches_consecutivas: 'Máximo de noches consecutivas',
  max_dias_consecutivos: 'Máximo de días de trabajo consecutivos',
  peso_preferencias: 'Importancia de las preferencias',
  peso_equidad_horas: 'Importancia del reparto de horas',
  peso_equidad_noches: 'Importancia del reparto de noches',
  peso_equidad_festivos: 'Importancia del reparto de festivos',
  tam_poblacion: 'Cuadrantes por generación',
  generaciones: 'Máximo de generaciones',
  elitismo: 'Mejores cuadrantes que se conservan',
  tam_torneo: 'Cuadrantes por torneo de selección',
  prob_cruce: 'Probabilidad de cruce (0 a 1)',
  prob_mutacion: 'Probabilidad de mutación (0 a 1)',
  paciencia: 'Generaciones sin mejora antes de parar',
  semilla: 'Semilla aleatoria (opcional)',
};

export const reglasIniciales = {
  descanso_minimo_horas: 12, descanso_tras_noche_horas: 12, descanso_tras_guardia_24_horas: 24,
  max_noches_consecutivas: 2, max_dias_consecutivos: 6, peso_preferencias: 1,
  peso_equidad_horas: 1, peso_equidad_noches: 1, peso_equidad_festivos: 1,
};

export const titulosCortos = {
  fraccion_jornada: 'Jornada', max_horas_semanales: 'Horas por semana',
  max_horas_mensuales: 'Horas por mes', max_horas_anuales: 'Horas por año',
  max_turnos_periodo: 'Límite de turnos', descanso_minimo_horas: 'Entre turnos',
  descanso_tras_noche_horas: 'Tras una noche', descanso_tras_guardia_24_horas: 'Tras guardia de 24 h',
  max_noches_consecutivas: 'Noches seguidas', max_dias_consecutivos: 'Días seguidos',
  peso_preferencias: 'Preferencias', peso_equidad_horas: 'Reparto de horas',
  peso_equidad_noches: 'Reparto de noches', peso_equidad_festivos: 'Reparto de festivos',
  tam_poblacion: 'Población', generaciones: 'Generaciones', elitismo: 'Élite',
  tam_torneo: 'Tamaño del torneo', prob_cruce: 'Cruce', prob_mutacion: 'Mutación',
  paciencia: 'Paciencia', semilla: 'Semilla',
};
