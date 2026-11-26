# Evaluación semanal comparada

Los CSV de esta carpeta conservan mediciones históricas. Los comandos en la revisión actual usan la estrategia adaptativa. El estudio de la optimización del motor se describe en el [informe de rendimiento](../performance/INFORME_RENDIMIENTO.md).

Desde la raíz, ejecutar `python -m studies.quality.scripts.evaluar`. El programa emite un CSV con las mediciones individuales. Los dos métodos usan las semillas 42 a 46. La población es de 10 individuos, con dos élites y un máximo de 10 generaciones tras G0. Para cada semilla, el script usa para la construcción repetida el número de cuadrantes que construyó el AG. En la serie archivada se registraron 90 construcciones por ejecución.

El escenario base usa el ejemplo original. El segundo requiere dos profesionales con competencia de triaje cada mañana y marca el domingo como festivo. El tercero conserva esa demanda con solo tres profesionales.

La construcción repetida mejora el coste del genético en las cinco comparaciones del ejemplo base. En triaje ambos cubren todas las plazas, con tres victorias para la construcción, una para el genético y un empate. Con plantilla insuficiente el genético obtiene 12 incumplimientos en las cinco semillas y la construcción obtiene 12 en cuatro y 13 en una. Los resultados se comparan primero por incumplimientos y después por coste blando. La evidencia se limita a estas variantes semanales y este presupuesto.

Las instancias se conservan en [scenarios/json/](scenarios/json/) y se pueden abrir con «Importar JSON» en Turnia o pasar a la CLI con `--entrada`. Los resultados CSV se guardan en [results/](results/). Los parámetros de cada serie se configuran al ejecutar la medición.

## Semanas exigentes de urgencias y UCI

Ejecutar `python -m studies.quality.scripts.evaluar --exigentes` para comparar las tres semanas con las mismas semillas y presupuesto que la serie base. Para obtener un cuadrante individual, ejecutar, por ejemplo, `python -m app.backend --entrada studies/quality/scenarios/json/uci_con_refuerzo.json --semilla 42`.

| Instancia | Plantilla | Plazas semanales | Horas de cobertura | Demanda |
| --- | ---: | ---: | ---: | --- |
| [Urgencias con pico de fin de semana](scenarios/json/urgencias_fin_de_semana.json) | 18 | 55 | 415 | Triaje por la mañana y por la tarde, además de atención general las 24 horas. De viernes a domingo se añade una plaza de tarde y otra de noche. |
| [UCI con refuerzo renal](scenarios/json/uci_con_refuerzo.json) | 17 | 59 | 470 | Cada mañana, tarde y noche exige una plaza de soporte avanzado además de las generales. Martes, jueves y sábado hay una guardia adicional de hemofiltración de 08:00 a 20:00. |
| [UCI con baja sobrevenida](scenarios/json/uci_con_baja.json) | 17 | 59 | 470 | Misma demanda y plantilla. La única diferencia es la baja del jueves de Diego, el único profesional de hemofiltración disponible ese día en la variante anterior. |

Las restricciones duras incluyen competencias por plaza, ausencias, topes de horas y turnos según contrato, 12 horas de descanso entre turnos y 24 tras una noche. Dos profesionales llegan al lunes tras la noche del domingo anterior. Las restricciones blandas ponderan peticiones de turno y de libranza, además del reparto de horas, noches y festivos ajustado a la fracción de jornada. El domingo de urgencias y el miércoles de UCI se tratan como festivos sintéticos.

En las dos primeras instancias se puede buscar el menor coste blando entre cuadrantes con cero incumplimientos. En la tercera, cubrir la guardia renal del jueves obligaría a vulnerar una ausencia o una competencia. Un cuadrante que deja solo esa plaza vacante y respeta todas las demás reglas alcanza el mínimo de un incumplimiento duro.

En las [30 ejecuciones registradas](results/semanas_exigentes.csv), ambos métodos cubrieron urgencias en las cinco semillas y el genético obtuvo menor coste blando en cada comparación. En la UCI con refuerzo, el genético encontró cinco cuadrantes factibles y la construcción repetida encontró uno. Con la baja, alcanzaron el mínimo de un incumplimiento en cinco y cuatro semillas, respectivamente.

## Escala con demanda diaria constante

Ejecutar `python -m studies.quality.scripts.medir_escala` desde la raíz. Se cruzan 7, 30 y 365 días con 8 y 32 profesionales. Cada horizonte solicita tres plazas al día. Aumentar la plantilla mantiene fija la demanda y cambia la disponibilidad por plaza. Las mañanas de cada séptimo día se sustituyen por guardias de 12 horas con competencia de triaje. Hay festivos sintéticos e historial de una noche previa.

El comando actual usa semilla 42, población de tres individuos, una generación tras G0, una élite y un límite de 300 segundos por caso. Las mediciones históricas usaron la misma configuración genética con el motor de su revisión. Los tiempos incluyen el arranque del proceso y excluyen la preparación de los datos. Son observaciones individuales con presupuesto pequeño. El coste blando depende de la plantilla y del horizonte.

En la primera serie (`results/escala.csv`) ambos casos anuales agotaron el límite de 20 segundos. La segunda serie (`results/escala_completa.csv`) utiliza un límite de 300 segundos. Una fila con estado «limite» solo registra la interrupción del cálculo.

Un perfil histórico con `cProfile` sobre 30 días y 32 personas registró 916 llamadas a `calcular_fitness`, con 1,36 segundos acumulados de 1,40 segundos del algoritmo. Las cinco llamadas a `reparar` acumularon 1,39 segundos e incluyen las evaluaciones completas que se realizaban dentro de la reparación. Los CSV de escala se midieron sin el perfilador.
