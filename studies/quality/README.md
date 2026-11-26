# Calidad de los cuadrantes de Turnia

Desde la raíz del repositorio:

```powershell
python -m studies.quality.scripts.evaluar
python -m studies.quality.scripts.medir_tiempo
python -m studies.quality.scripts.medir_escala
```

Los comandos escriben CSV y JSON en `results/`. Con `--salida RUTA` se puede repetir el estudio en otro directorio. Las cuatro instancias comparativas se pueden importar en Turnia o usar con `python -m app.backend --entrada RUTA --semilla 42`. Las instancias de escala se generan en código. La batería original, con sus instancias y CSV, se conserva en Git en la revisión `5f6d31f`.

| Caso | Diseño | Qué se mide |
| --- | --- | --- |
| Equidad | 42 plazas, 12 profesionales intercambiables, preferencias de turno y libranza y dos festivos sintéticos | Calidad blanda una vez cubierta toda la demanda |
| UCI con refuerzo | 59 plazas, 17 profesionales, soporte avanzado y tres guardias renales, una de 24 h | Cobertura y coste de coordinar guardias, noches y relevo bajo descansos obligatorios |
| UCI con baja | Mismo caso con la baja del único especialista disponible el jueves | Distancia a la cota inferior y diagnóstico de la plaza sin candidato |
| Frontera temporal | 31 de octubre a 3 de noviembre, cuatro plazas y dos profesionales con historial | Descanso al entrar en el horizonte, cómputo de horas por mes y reparto de una noche entre semanas ISO |
| Escala | 7, 30 y 365 días con 12, 24 y 36 profesionales, respectivamente, y 6, 9 y 12 plazas diarias | Cobertura y coste en horizontes crecientes, con demanda creciente |

## Comparación de métodos

Ambos métodos usan `calcular_fitness`, reparación incremental adaptativa, cinco semillas (42–46) y los mismos diez candidatos iniciales por semilla. El AG conserva dos élites y puede generar ocho hijos en cada una de las diez generaciones posteriores. La construcción repetida obtiene cada candidato a partir de un cromosoma vacío y continúa la secuencia aleatoria tras la población inicial. Recibe exactamente el mismo número de candidatos nuevos que construye el AG, hasta 90. Los métodos pueden realizar distinto trabajo dentro de cada reparación y el AG puede reutilizar evaluaciones. El presupuesto iguala candidatos, y los tiempos de pared se miden por separado, con el AG primero.

La clave de evaluación ordena primero los incumplimientos duros (`H`) y después el coste blando ponderado (`B`). El CSV registra cada ejecución, el mejor resultado inicial y final, y el momento en que se detecta el primer lote factible. Los tiempos de detección son cotas superiores al tiempo hasta el candidato exacto porque se observan al cierre de cada lote. El JSON añade tasas, media, desviación muestral y rango por método e instancia, y el detalle de incidencias del mejor cuadrante. La cobertura se calcula como la proporción de plazas ocupadas.

En la UCI con baja, el dominio de la guardia renal del jueves está vacío. Dejar únicamente esa plaza sin cubrir certifica el mínimo `H=1`. La cobertura del resto se comprueba con el evaluador completo. El modelo cuenta todas las vacantes como incumplimientos duros y el experimento no incorpora pesos de prioridad clínica.

La frontera temporal incluye diez comprobaciones dirigidas. Se verifica el descanso justo a las 24 horas del fin de la noche, además del cómputo al cruzar la medianoche. En variantes del mismo caso, 32 h en octubre y 24 h en la nueva semana se aceptan al alcanzar exactamente el tope. Una hora de exceso activa únicamente la infracción del período correspondiente. La enumeración de las 108 asignaciones completas compatibles con los dominios de entrada encontró 21 factibles y certificó un coste blando óptimo de 0,375. Ambos métodos alcanzaron ese óptimo en las cinco semillas. Las comprobaciones, el testigo óptimo y las comparaciones emparejadas por semilla se guardan en `comparacion.json`.

| Instancia | Factibles AG / repetida | Coste blando medio AG / repetida |
| --- | ---: | ---: |
| Equidad | 5/5 · 5/5 | 32,27 · 47,08 |
| UCI con refuerzo | 5/5 · 5/5 | 108,63 · 140,12 |
| UCI con baja | 0/5 · 0/5 | 106,72 · 137,54 |
| Frontera temporal | 5/5 · 5/5 | 0,38 · 0,38 |

En la UCI con refuerzo, los dos métodos detectaron factibilidad en el lote inicial en las cinco semillas. La mejora del AG apareció en el coste blando final. Con la baja, ambos métodos alcanzaron `H=1` en las cinco semillas y señalaron la guardia renal del jueves como única vacante.

## Comparación a igual tiempo de pared

Se repiten equidad y UCI con refuerzo con 15 semillas distintas (101–115). A partir de la misma población inicial se mide la mejor puntuación disponible a 50, 150 y 300 ms en equidad y a 0,5, 1,5 y 3 s en UCI. Los plazos se fijaron usando los órdenes de magnitud de la batería de 90 candidatos. Las ejecuciones se hacen en serie con el orden de los métodos alternado por semilla y los datos precalculados antes del cronómetro.

El AG informa al cerrar cada generación. La construcción repetida informa al cerrar el lote inicial y tras cada candidato posterior. En cada corte se cuenta solo el último resultado disponible. Si falta el lote inicial, el CSV registra el coste y los incumplimientos como ausentes, y el resumen cuenta por separado los pares que se pudieron comparar. El coste blando de un par se compara cuando ambos resultados tienen el mismo número de incumplimientos. Los tres cortes de una semilla proceden de la misma ejecución y no son réplicas independientes.

En UCI, a 0,50 s la construcción repetida tenía 15 resultados factibles y el AG publicaba 13 resultados, todos factibles. A 3 s los dos tenían 15 resultados factibles y el AG obtuvo menor coste blando en los 15 pares, con medias de 93,08 y 138,55. En equidad, a 0,30 s el AG ganó 14 de 15 pares y ambos dieron cobertura completa. Se conservan los seis cortes, las tasas y el desglose de victorias en `tiempo_pared.csv` y `tiempo_pared.json`.

## Escala

Se mide el AG adaptativo con tres semillas (42–44), tres individuos iniciales, una élite y hasta una generación adicional. Cada caso ocupa un proceso independiente con 300 s de plazo. La escala incluye triaje, ausencias repartidas, noches previas y topes semanales, mensuales y anuales. El CSV distingue tiempo de cálculo y tiempo de pared del proceso. Una ejecución que alcanza el límite queda sin métricas de calidad. En la serie principal cambian juntos el horizonte y la plantilla. Una variante repite 30 días con la misma plantilla y aumenta de 9 a 15 plazas diarias, manteniendo las dos plazas especializadas de triaje de cada día.

Las nueve ejecuciones de la serie principal cubrieron toda la demanda. Los tiempos medianos de pared fueron 0,22 s para 42 plazas, 0,28 s para 270 y 2,86 s para 4.380. En el caso anual, el coste blando osciló entre 44,41 y 49,68. La variante mensual de 450 plazas elevó la mediana a 11,60 s y dejó entre 23 y 25 vacantes por semilla. La factibilidad de esa variante queda abierta con un presupuesto mayor o un método exacto. En el diseño anterior se interrumpió un piloto anual de 18 plazas diarias. La serie publicada mide 12 plazas diarias en ese horizonte.
