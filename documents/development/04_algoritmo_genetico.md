# 04. Algoritmo genético y reparación

[Índice](README.md) · [Modelo](03_modelo_y_restricciones.md) · [Pruebas](07_pruebas_y_evaluacion.md)

## Representación y precalculados

Un cromosoma es una tupla con un ID de profesional o `None` por plaza de
cobertura. `ProblemaPlanificacion.puestos` repite cada turno tantas veces como
indica su cobertura, en el orden de entrada. Si el primer turno tiene dos plazas y el segundo solo una,
`("E01", None, "E03")` asigna a `E01` al primero, deja su segunda plaza
vacante y asigna a `E03` al segundo.

| Propiedad calculada en el primer acceso | Uso |
| --- | --- |
| `ProblemaPlanificacion.puestos` | Índice estable del cromosoma, compartido por reparación, evaluación y salida. |
| `ProblemaPlanificacion.candidatos_por_turno` | Profesionales con las competencias requeridas y sin ausencias que intersecten el turno. Cada plaza del mismo turno comparte los candidatos. |
| `Turno.inicio`, `fin`, `es_noche`, `tramos` | Intervalo civil, clasificación nocturna y horas por fecha, reutilizados con independencia del candidato. |

El filtro estático deja para la reparación las comprobaciones que dependen de
las asignaciones, como descanso, topes y rachas. El modelo también define
`rangos_solapamiento`. Los recorridos actuales de reparación y evaluación
comprueban los intervalos con sus propias estructuras. [Modelo y propiedades](../../app/backend/domain/models.py)

## Ciclo evolutivo

1. `generar_poblacion` llama a `reparar` sobre un cromosoma vacío para cada
   individuo. La puntuación de esta población constituye G0.
2. `algoritmo_genetico` ordena por la clave lexicográfica
   `(incumplimientos_duros, penalizacion_blanda)` y registra la mejor clave.
3. Si continúa, copia la élite. Para cada nueva plaza de población selecciona
   dos progenitores por torneos independientes sin reemplazo dentro de cada
   muestra. El torneo usa hasta el tamaño de población.
4. Aplica cruce de un punto con la probabilidad configurada. Con menos de dos
   genes o sin cruce conserva el primer progenitor. La mutación sortea por
   gen si lo sustituye por un ID de la plantilla o una vacante.
5. Repara el descendiente, completa la población y vuelve a puntuar. Para al
   alcanzar el máximo de generaciones posteriores a G0, la clave `(0, 0)`
   o `paciencia` generaciones consecutivas sin mejora estricta.

La caché de `Evaluacion` vive en una ejecución y usa la tupla del cromosoma
como clave. Comparte evaluaciones de duplicados al puntuar una generación y
solo conserva las de los cromosomas que pasan como élite a la siguiente.
En cada fallo de caché se llama a `calcular_fitness`, el evaluador de referencia
que produce la clave y el diagnóstico completo. El resultado devuelve la
evaluación de la población final correspondiente al mejor cromosoma. [Bucle evolutivo](../../app/backend/algorithm/genetic_algorithm.py)

| Parámetros de `ConfiguracionAG` | Valores por defecto |
| --- | --- |
| `tam_poblacion`, `generaciones`, `elitismo`, `tam_torneo` | 30, 50, 2, 3 |
| `prob_cruce`, `prob_mutacion`, `paciencia` | 0,85, 0,08, 15 |
| `semilla`, `reparacion` | `None`, `adaptativa` |

Con la misma entrada y orden, configuración, revisión y entorno, un
`Random` local con semilla fija permite repetir las decisiones de búsqueda.
El tiempo depende del equipo y su carga.

## Evaluación incremental y reversión

`EstadoReparacion` arranca con las plazas vacías y un calendario por
profesional inicializado con el historial fijo. `apply` prueba un ID en una
plaza vacía. Actualiza los intervalos y descansos, horas por período, límites
de turnos, rachas, preferencias afectadas y totales de carga de esa persona.
Eliminar una vacante resta una infracción dura. La inserción se confirma si
el total duro disminuye, lo que mantiene las vacantes como únicas
infracciones del estado aceptado. `rollback` restaura los cambios en orden
inverso y los intentos anidados pueden deshacerse juntos.

Los índices ordenados acotan los intervalos que pueden entrar en conflicto.
Cerca de un tope de horas, el acumulador reproduce el orden de suma de
`calcular_fitness`. La dispersión de horas, noches y festivos se materializa
cuando se pide el coste blando para comparar reparaciones. El oráculo completo
sigue siendo la referencia de las [pruebas de equivalencia](07_pruebas_y_evaluacion.md).
[Implementación incremental](../../app/backend/algorithm/incremental.py)

## Estrategias de reparación

| Valor | Construcción y rescate |
| --- | --- |
| `aleatoria` | Recorre las plazas en orden barajado y devuelve la construcción incremental. |
| `mrv` | Construye priorizando las plazas con menos candidatos viables y prueba intercambios para las vacantes. |
| `adaptativa` | Construye en orden aleatorio. Si hay vacantes, prueba inserciones directas e intercambios. Si persisten, construye otro cuadrante desde vacío con MRV y el mismo rescate. Devuelve el menor por clave lexicográfica, con preferencia por la primera construcción en empate. |

Para una plaza, el orden de candidatos favorece el gen heredado, después la
menor carga de horas dividida por la fracción de jornada y, en empate, el
orden barajado. Una asignación heredada está sujeta a las mismas comprobaciones
que cualquiera de sus alternativas.

- **MRV (mínimo número de valores restantes).** Agrupa plazas por turno y
  calcula cuántos candidatos son viables en el estado parcial. Elige el
  grupo con el menor dominio y desempata con el orden barajado de la plaza.
  Al asignar a alguien, vuelve a comprobar su viabilidad en los grupos
  pendientes para los que era candidato estático.
- **Intercambio local.** Intenta primero cubrir la vacante directamente.
  Si sigue abierta, prueba mover a un profesional de otra plaza a la
  vacante y cubrir su origen con un relevo distinto. Reconstruye solo el
  calendario del donante al retirar su asignación. Confirma la cadena si
  disminuye el recuento duro y revierte los cambios en otro caso. Examina
  hasta 48 plazas de origen elegibles por vacante.

Por ejemplo, si `E01` tiene una competencia indispensable para una plaza
vacante y ocupa un turno general, el intercambio puede mover a `E01` a la
vacante y asignar `E02` al turno general si ambos movimientos son viables.
La exploración es voraz y acotada, por lo que puede devolver vacantes en una
instancia factible. [Operadores de reparación](../../app/backend/algorithm/operators.py)
