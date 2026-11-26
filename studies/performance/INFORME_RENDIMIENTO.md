# Rendimiento del planificador genético de enfermería

Estudio realizado el 25 de noviembre de 2026 sobre el motor Python del TFG. Las instancias representan servicios de urgencias sintéticos con las familias de restricciones implementadas en el repositorio. Para trasladarlas a un centro concreto se necesitan sus dotaciones por turno, contratos, calendario, historial y reglas aplicables. [Modelo del repositorio](../../documents/development/03_modelo_y_restricciones.md) · [Guía laboral del SAS](https://www.sspa.juntadeandalucia.es/servicioandaluzdesalud/profesionales/guia-laboral/jornadas-vacaciones-permisos-y-licencias)

Las secciones 1 a 9 conservan el diagnóstico y las mediciones originales. Las secciones 10 a 13 documentan las optimizaciones y la repetición final con el motor actual. Para comparar ambas revisiones, véase la [batería completa antes y después](#batería-completa-antes-y-después).

## 1. Entorno y límites

| Recurso | Valor |
| --- | --- |
| Procesador | AMD Ryzen 7 5700X, 8 núcleos físicos, 16 hilos lógicos |
| Memoria física | 31,9 GiB visibles, 21,3 GiB disponibles en el diagnóstico |
| Entorno | Windows 11 25H2, compilación 26200, CPython 3.14.7 de 64 bits |
| Paralelismo | Un proceso de cálculo de prioridad inferior a la normal, con un supervisor ligero |
| Protección de memoria | 512 MiB de memoria comprometida por proceso mediante un Job Object de Windows. El supervisor comprueba al menos 4 GiB libres de RAM y de memoria comprometible antes de cada arranque. |
| Protección de tiempo | 25 s en S, 45 s en M, 115 s en L y 720 s en total para la batería. El supervisor mata y recoge el proceso si se agota su plazo. |

El pico medido por el Job Object es memoria comprometida del proceso. La disponibilidad se comprueba entre ejecuciones. Se registraron la versión de Python y las huellas SHA-256 del motor y del banco de pruebas. El motor se ejecutó desde el árbol de trabajo con base Git `f0d9b6b31be39e41e01f4269a1e0bfa125056526`. [Metadatos de la batería](datos/bateria/resultados.json) · [Semántica de los límites de Windows](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_extended_limit_information)

## 2. Diagnóstico del algoritmo

El cromosoma es una tupla inmutable con un gen por plaza de cobertura. Cada gen contiene el ID de una de las `N` personas o `None`. Un turno con cobertura mínima de `c` genera `c` plazas. Con `Q` plazas, el espacio bruto es `(N + 1)^Q` y distingue las permutaciones de plazas idénticas. La reparación y las restricciones reducen los cuadrantes que se visitan. [models.py](../../app/backend/domain/models.py)

| Parte | Implementación |
| --- | --- |
| Duras | Cobertura, ausencias, competencias, solapamiento, descanso general y tras noche o G24, topes de horas semanales ISO, mensuales y anuales, máximo de turnos en el horizonte y rachas de días trabajados y noches. Usa el historial para descansos, horas y rachas que cruzan el inicio. |
| Blandas | Suma de pesos de preferencias incumplidas y desviación absoluta media respecto a la media de horas, noches y festivos, normalizados por fracción de jornada. Cada componente se pondera por separado. |
| Función objetivo | Minimización lexicográfica de `(n.º de incumplimientos duros, coste blando)`. Con el mismo número de infracciones duras decide el coste blando. |
| Generación inicial | Repara un cromosoma vacío por individuo. La reparación recorre las plazas en orden aleatorio, filtra por competencias y ausencias y prioriza el gen heredado y la menor carga relativa a la jornada. |
| Selección y cruce | Dos torneos independientes sin reemplazo dentro de cada torneo. Se selecciona el mejor evaluado de cada muestra. Cruce de un punto con probabilidad 0,85. |
| Mutación y reparación | Cada gen se reemplaza con probabilidad 0,08 por un ID aleatorio o un hueco. Se reconstruye el hijo y se acepta cada inserción si reduce el número de infracciones duras. Cada intento calcula de nuevo el fitness del cromosoma completo. |
| Valores por defecto | 30 individuos, 50 generaciones además de la evaluación G0, 2 élites, torneo de 3 y paciencia de 15 generaciones. La semilla es opcional. |
| Parada | Tope de generaciones, fitness `(0, 0)` o 15 generaciones consecutivas sin mejora estricta con la paciencia por defecto. Las élites se reutilizan como tuplas y se reevalúan en la siguiente generación. |

La API de trabajos también aplica un plazo cooperativo, con 300 s por defecto. La batería llama al motor directamente y lo supervisa desde otro proceso con los plazos de la sección 1. [fitness.py](../../app/backend/domain/fitness.py) · [genetic_algorithm.py](../../app/backend/algorithm/genetic_algorithm.py) · [operators.py](../../app/backend/algorithm/operators.py) · [server.py](../../app/backend/server.py)

**Coste de una evaluación.** Sean `H` las asignaciones históricas, `Tᵢ` los turnos históricos y nuevos de la persona `i`, `Aᵢ` sus intervalos de ausencia y `Pᵢ` sus preferencias. Se recrean las plazas y los índices en `O(Q + N + H)`. Se recorre cada plaza ocupada y hasta `Aᵢ` ausencias de la persona asignada. Se ordenan los calendarios y las fechas de racha en hasta `O(Σ Tᵢ log(Tᵢ + 1))`. Se examinan parejas de turnos para detectar descansos y solapamientos. El recorrido puede cortar temprano, pero `todos[i + 1:]` crea una nueva sublista en cada iteración externa y ya implica `O(Σ Tᵢ²)` copias de referencias en conjunto. Las preferencias pueden recorrer todo el calendario de la persona, en hasta `O(Σ Pᵢ(Tᵢ + 1))`. Los tramos por medianoche y la acumulación horaria son lineales en turnos porque el modelo limita su duración a 24 horas. El evaluador materializa además los objetos de diagnóstico y los cuatro costes blandos.

**Coste de la ejecución.** Para `G` generaciones completadas, `P` individuos y `E` élites, el motor hace `P(G + 1)` evaluaciones directas y `P + (P − E)G` reparaciones. Cada reparación puede hacer hasta `Q(N + 1)` evaluaciones completas, una de referencia por plaza y una por candidato probado, con otra conversión a tupla de `Q` genes en cada llamada. También recorre y ordena candidatos por plaza. Mutar y cruzar recorren o copian hasta `Q` referencias por hijo. El espacio bruto explica por qué se usa una heurística. El volumen de reconstrucción observado explica el tiempo de este motor concreto.

## 3. Diseño y calibración

| Escenario | Personas × días | Plazas M / T / N | Total de plazas | Especializadas | Horas pedidas | Festivos | Ausencias, persona-días | Log₁₀ espacio bruto |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| S · base | 18 × 14 | 42 / 42 / 28 | 112 | 42 | 868 | 3 | 4 | 143,22 |
| M · mensual | 42 × 28 | 196 / 180 / 152 | 528 | 84 | 4.152 | 5 | 14 | 862,47 |
| L · estrés | 80 × 35 | 455 / 435 / 330 | 1.220 | 210 | 9.530 | 6 | 64 | 2.328,35 |

El calendario sintético comienza el lunes 1 de febrero de 2027. M y T duran 7 horas y N dura 10 horas. La dotación diaria M/T/N es 3/3/2 en S, 7/6/5 en M y 13/12/9 en L. M y L añaden una plaza de tarde y una de noche de viernes a domingo. Se marcan los domingos y una fecha adicional como festivos. Las plazas especializadas requieren triaje en M/T o soporte de urgencias en N.

El descanso configurado es de 12 h en general y 24 h tras noche o G24. Se limitan las rachas a seis días con trabajo y dos noches consecutivas. Los contratos al 100 % tienen topes sintéticos de 42 h/semana, 170 h/mes y 1.700 h/año, que se reducen proporcionalmente en los contratos al 80 %. También hay un máximo de turnos por horizonte. La entrada incluye una noche previa y en M y L añade una G24 histórica. El tope anual está activo y el historial cubre el borde del horizonte. Se evalúan 36, 168 y 400 preferencias, respectivamente, con pesos globales de 3 para preferencias, 1 para equidad de horas y 2 para equidad de noches y festivos.

Cada instancia tiene un cuadrante testigo generado por rotación y validado con `calcular_fitness`. Las ausencias se colocaron en ventanas compatibles con ese cuadrante para asegurar la factibilidad incluso en L. El AG busca a partir de la instancia y el testigo se reserva para la verificación. Su fitness fue `(0, 136,92)` en S, `(0, 559,92)` en M y `(0, 1.298,81)` en L. El testigo da una referencia factible de coste. Las cinco semillas miden sensibilidad a la aleatoriedad del AG sobre una sola instancia por tamaño. [Generador y testigo](escenarios.py)

| Piloto, semilla 41 | Población | Generaciones posteriores a G0 | Pared total | G0 | Generación media | Pico |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| S | 3 | 4 | 2,87 s | 0,78 s | 0,41 s | 21,0 MiB |
| M | 2 | 1 | 18,16 s | 13,10 s | 4,63 s | 21,0 MiB |
| L | 2 | 0 | 71,89 s | 71,42 s | — | 21,5 MiB |

El piloto S precedió a M y L. La batería intercaló S, M y L por semilla, de la 42 a la 46. Se fijaron `5/9`, `2/3` y `2/1` como población y tope de generaciones de S, M y L. Se mantuvieron cruce, mutación y paciencia de producción y se usó una élite. S conservó el torneo de tres. En M y L se usó torneo de uno para que ambos individuos puedan actuar como progenitores. Con una población de dos, un torneo de dos o más selecciona siempre al mejor si la clave es única. El torneo de uno equivale a muestreo uniforme. [Plan fijado](plan.json) · [Piloto S](datos/piloto-s/resultados.json) · [Pilotos M y L](datos/piloto-escala/resultados.json)

La pared total mide arranque, cálculo y entrega del resultado por el proceso hijo. G0 incluye la inicialización y la primera evaluación de la población. El tiempo medio por generación usa los intervalos G1 en adelante, con selección, cruce, mutación, reparación y evaluación. El medidor ligero cronometra cada llamada a `calcular_fitness` en los dos puntos de entrada. Las ejecuciones con `cProfile` se hacen aparte. Los máximos individuales se miden en tiempo de pared y pueden verse afectados por planificación del sistema. Las desviaciones estándar son muestrales y la calidad final se calcula sobre ejecuciones completas. El historial conserva la clave y el instante de cada generación alcanzada.

## 4. Resultados y convergencia

La batería completó **15 de 15 ejecuciones en 11 min 25 s**. Las 15 cubrieron el 100 % de las plazas y obtuvieron cero incumplimientos duros desde G0. Todas finalizaron en su tope de generaciones. En las tablas, los valores con `±` indican media y desviación estándar muestral sobre cinco semillas.

| Escenario | Tiempo total por semilla | Tiempo del AG | G0 | Media por generación G1+ | Pico de memoria |
| --- | ---: | ---: | ---: | ---: | ---: |
| S | 9,15 ± 0,04 s | 8,72 ± 0,04 s | 1,25 ± 0,03 s | 0,831 ± 0,002 s | 20,93 ± 0,23 MiB |
| M | 27,70 ± 0,83 s | 27,27 ± 0,83 s | 12,86 ± 0,58 s | 4,80 ± 0,11 s | 21,06 ± 0,11 MiB |
| L | 100,12 ± 0,74 s | 99,66 ± 0,75 s | 72,84 ± 0,13 s | 26,82 ± 0,82 s | 21,44 ± 0,29 MiB |

| Escenario | Factibles | Duras | Coste blando en G0 | Coste blando final | Mejor fitness y semilla | Preferencias incumplidas |
| --- | ---: | ---: | ---: | ---: | --- | ---: |
| S | 5/5 | 0 ± 0 | 120,95 ± 1,17 | 101,30 ± 8,33 | 0 duras · 89,29 blando · 45 | 22,00 ± 2,24 de 36 |
| M | 5/5 | 0 ± 0 | 536,81 ± 23,10 | 527,68 ± 30,22 | 0 duras · 498,75 blando · 44 | 124,60 ± 7,93 de 168 |
| L | 5/5 | 0 ± 0 | 1.239,33 ± 13,78 | 1.235,23 ± 19,76 | 0 duras · 1.207,47 blando · 42 | 310,20 ± 5,36 de 400 |

Los cuatro componentes blandos aportaron penalización en cada solución final. El recuento de preferencias incumplidas es discreto. La equidad de horas, noches y festivos se mide como dispersión continua y su valor ponderado se conserva en el desglose JSON. El porcentaje simple de preferencias cumplidas fue 38,89 ± 6,21 % en S, 25,83 ± 4,72 % en M y 22,45 ± 1,34 % en L. El término de preferencias aportó en promedio el 91,8 %, 98,3 % y 99,4 % del coste final, respectivamente. El coste bruto crece con el número de peticiones y su comparación de calidad se hace sobre G0 dentro de cada instancia.

| Escenario | Semillas que mejoraron G0 | Reducción relativa del coste blando | Última mejora por semilla 42 a 46 | Generaciones finales sin mejora |
| --- | ---: | ---: | --- | ---: |
| S | 5/5 | 16,22 ± 7,20 % | 9, 9, 9, 8, 8 | 0,40 ± 0,55 |
| M | 3/5 | 1,74 ± 1,72 % | 3, 3, 2, 0, 0 | 1,40 ± 1,52 |
| L | 1/5 | 0,33 ± 0,75 % | 1, 0, 0, 0, 0 | 0,80 ± 0,45 |

G0 como última mejora indica que el mejor fitness ya estaba en la población inicial. Ninguna ejecución agotó la paciencia de 15 generaciones. El tope más largo de la batería era de nueve generaciones y tres semillas S seguían mejorando en G9. La menor mejora en M y L describe los presupuestos reducidos, con poblaciones más pequeñas y menos oportunidades de generar hijos. El diseño permite medir esa pérdida de margen para evolucionar. Aislar el efecto del tamaño de la instancia sobre la calidad requeriría igualar el presupuesto de operadores o el tiempo. [Historial de las quince ejecuciones](datos/bateria/resultados.json)

## 5. Escalabilidad y límite observado

| Escenario | G0 por individuo | G1+ por hijo | Llamadas a fitness por reparación | Evaluación media | Media del máximo por semilla | Máximo observado |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| S | 0,249 ± 0,007 s | 0,208 s | 242,2 ± 1,0 | 0,862 ± 0,005 ms | 2,27 ± 0,22 ms | 2,58 ms · semilla 43 |
| M | 6,43 ± 0,29 s | 4,80 s | 1.279 ± 22 | 4,23 ± 0,06 ms | 10,56 ± 0,68 ms | 11,46 ms · semilla 42 |
| L | 36,42 ± 0,07 s | 26,82 s | 3.172 ± 14 | 10,40 ± 0,06 ms | 23,80 ± 1,23 ms | 25,00 ms · semilla 45 |

G0 por individuo divide el tiempo de construcción y evaluación inicial por el tamaño de la población. G1+ por hijo divide el intervalo medio de generación por los hijos nuevos e incluye el resto del trabajo de esa generación. Los máximos de evaluación ocurrieron dentro de `reparar`. De S a L las plazas se multiplicaron por 10,9, las llamadas por reparación por 13,1 y el coste medio de una evaluación por 12,1. El tiempo de G0 por individuo creció unas **146 veces**. Cambiaron a la vez horizonte, plantilla, cobertura y ausencias, así que las razones describen esta progresión conjunta. Ajustar por separado un exponente para cada factor requeriría un diseño factorial.

El proceso consumió en promedio entre el 99,6 % y el 99,7 % de un segundo de CPU por segundo de algoritmo, según escenario, con un pico de memoria de **21,71 MiB** en la batería. La limitación observada fue el tiempo de CPU de la reconstrucción secuencial. En L, G0 absorbió el 73 % del tiempo del AG y el hijo de G1 consumió otros 26,82 s de media. Si un segundo hijo costara lo mismo, G2 quedaría alrededor de 126,5 s de cálculo frente al corte de 115 s. Con la tasa de construcción observada, 30 individuos como los de producción requerirían del orden de 18,2 minutos solo para G0 en L y 3,2 minutos en M. Son proyecciones lineales de la inicialización local. Los presupuestos de producción y G2 de L quedan como puntos a medir directamente.

El límite caracteriza la combinación de esta implementación, estas instancias y el presupuesto de tiempo elegido. Los cuadrantes testigo y la cobertura observada muestran que la factibilidad de estas tres entradas se alcanza antes de la fase evolutiva. La familia de cargas con escasez estructural requiere otras instancias.

## 6. Perfil del proceso

El perfilador nativo `cProfile` se ejecutó por separado. El tiempo propio de una función excluye lo consumido por sus subllamadas. El acumulado incluye las subllamadas y se solapa con las filas descendientes. Se usó el reloj de pared de alta resolución para localizar el coste por función y se comprobó la relación entre el tiempo CPU y el tiempo de pared de cada perfil. También se tomó un perfil S con reloj CPU del hilo. En esta máquina el reloj CPU de Windows avanzó en saltos de 15,625 ms en la prueba de resolución, por lo que su desglose por función es de corroboración. [Documentación de cProfile y pstats](https://docs.python.org/3.14/library/profile.html)

| Escenario y reloj | Operación perfilada | CPU/tiempo perfilado | Llamadas a `calcular_fitness` | Evaluador, propio / acumulado | Reparación, propio / acumulado |
| --- | --- | ---: | ---: | ---: | ---: |
| S, pared | AG con 3 individuos y 4 generaciones | 99,52 % | 2.736 | 28,64 % / 98,69 % | 0,52 % / 99,17 % |
| M, pared | AG con 2 individuos hasta G0 | 99,80 % | 2.974 | 25,37 % / 99,42 % | 0,24 % / 99,91 % |
| L, pared | Una reparación inicial desde cromosoma vacío | 99,70 % | 3.433 | 24,10 % / 99,44 % | 0,21 % / raíz del perfil |
| S, CPU del hilo | AG con 3 individuos y 4 generaciones | 99,76 % | 2.736 | 23,73 % / 98,93 % | 0,27 % / 99,07 % |

**`calcular_fitness` fue la función con más tiempo propio en los cuatro perfiles.** El perfil S con reloj CPU reprodujo la clave y el número de llamadas del perfil S de pared. En la batería, el 99,50 % de las llamadas al evaluador en S, el 99,88 % en M y el 99,96 % en L se originaron dentro de la reparación. Eso explica el alto tiempo acumulado de `reparar` con un tiempo propio inferior al 1 %. En el perfil S del AG completo, selección, cruce y mutación sumaron menos del 0,02 % acumulado. [Datos de pared](datos/perfil/resultados.json) · [Verificación con reloj CPU](datos/perfil-cpu/resultados.json)

| Función | Perfil S | Perfil M | Perfil L |
| --- | ---: | ---: | ---: |
| `Turno.fin`, tiempo propio | 15,87 % | 18,06 % | 18,76 % |
| `Turno.inicio`, tiempo propio | 6,64 % | 8,14 % | 8,52 % |
| `tramos_diarios`, tiempo acumulado | 28,26 % | 29,64 % | 27,96 % |
| `estado_dia`, tiempo acumulado | 10,49 % | 15,12 % | 17,54 % |
| `ProblemaPlanificacion.puestos`, tiempo acumulado | 1,54 % | 1,07 % | 0,87 % |

En la reparación de L se invocó `Turno.fin` 15,2 millones de veces, `Turno.inicio` 31,4 millones y `estado_dia` 1,37 millones. Precalcular los límites de los turnos y sus tramos ataca trabajo repetido presente en el perfil. Evitar las evaluaciones completas durante la reparación reduce además el recorrido de calendarios, las comprobaciones de preferencias y la reconstrucción de las plazas. [Evaluador](../../app/backend/domain/fitness.py) · [Propiedades del modelo](../../app/backend/domain/models.py)

El primer intento con reloj CPU usó la configuración S completa de la batería y se interrumpió a los 35 s por la sobrecarga de instrumentación. La repetición con el alcance del perfil S de pared terminó en 12,19 s. Pilotos, batería y perfiles sumaron **15 min 35 s** de tiempo medido, incluido el intento interrumpido. Los tiempos de escalabilidad se obtuvieron en las ejecuciones de la batería.

## 7. Propuestas a partir del diagnóstico inicial

| Prioridad | Cambio | Impacto esperado | Esfuerzo | Cómo verificar |
| --- | --- | --- | --- | --- |
| 1 | Implementar un verificador incremental de factibilidad para la reparación. Mantener calendario ordenado por persona, horas por semana/mes/año, número de turnos y rachas. Probar una inserción y actualizar solo la persona, los días y los períodos afectados. | Muy alto | Medio–alto | Comparar decisiones contra el evaluador actual en inserciones, rechazos y reversiones. Incluir ausencias nocturnas, guardias que contienen varios turnos, semanas ISO, cambios de mes/año e historial. Medir llamadas completas por reparación, segundos por reparación y claves de salida con las mismas semillas. |
| 2 | Precalcular por instancia las plazas, índices de persona, inicio/fin de los turnos, tramos diarios y candidatos por competencias y ausencias, compartiendo los datos entre reparaciones. Iterar parejas por índice para eliminar las copias de `todos[i + 1:]`. | Alto | Bajo–medio | Comparar las evaluaciones completas y el conjunto de candidatos con el motor actual. Mantener desempates y orden de consumo del RNG durante la prueba de equivalencia. |
| 3 | Evaluar las blandas en cromosomas completos. Reutilizar las evaluaciones de las élites y de cromosomas idénticos dentro de una generación. | Medio | Bajo | Contar llamadas evitadas y comparar historial de fitness y resultado final, incluidos empates. Limitar cualquier caché persistente con una medición de memoria. |
| 4 | Asignar primero plazas con pocos candidatos y pasar a reparaciones locales con intercambios y cadenas cortas cuando quede una vacante. Comparar contra construcción aleatoria repetida con las mismas reparaciones y el mismo presupuesto de pared. | Alto para cobertura si la instancia es ajustada | Medio | Medir porcentaje de semillas factibles, tiempo hasta primera solución y preferencias entre soluciones factibles, también con ausencias concentradas y escasez de competencias. |
| 5 | Ajustar población, torneo y mutación por presupuesto. Comparar 2, 4 y 8 individuos con torneos menores que la población y probar mutaciones de intercambio o por bloque de turnos. | Medio para calidad | Medio | Medir mejora sobre G0 y sobre la construcción repetida a tiempo fijo. Registrar diversidad y número de reparaciones. |
| 6 | Evaluar representación compacta y paralelismo después de reducir el coste local. Usar índices enteros y vectores para operaciones de calendario que lo permitan. Probar 2 y luego 4 procesos para semillas o individuos independientes, con semillas por tarea. | Dependiente del nuevo perfil | Medio–alto | Medir rendimiento por núcleo, coste de serialización al arrancar procesos en Windows, pico total y estabilidad de los resultados. |

La tabla recoge las hipótesis iniciales. Las fases posteriores miden el efecto de los precalculados, la caché, la evaluación incremental y la reparación adaptativa. El alcance real de cada cambio se describe en las secciones 10 a 13.

## 8. Trabajo futuro

- Usar un enfoque memético que emplee el AG para explorar cuadrantes y búsqueda local para intercambiar turnos o reasignar cadenas cortas alrededor de vacantes. Compararlo con construcción repetida y con una referencia CP-SAT de presupuesto equivalente en instancias pequeñas y representativas.
- Estudiar un frente de Pareto con NSGA-II para preferencias, equidad nocturna, festivos y horas dentro del conjunto factible. Si una emergencia obliga a considerar déficit, definir qué vacantes pueden aceptarse manteniendo descansos y competencias. [Deb et al., NSGA-II](https://doi.org/10.1109/4235.996017)
- Probar replanificación ante bajas sobrevenidas con horizonte rodante, bloqueando los turnos ejecutados, conservando el historial real y penalizando cambios sobre el cuadrante publicado. Medir latencia, plazas recuperadas y número de personas afectadas. [Protocolo multietapa INRC-II](https://arxiv.org/abs/1501.04177)
- Ampliar el diseño a varias instancias por tamaño. Variar de forma factorial horizonte, plantilla, plazas por día, competencias y concentración de ausencias. Añadir días de alta presión deliberadamente inviables con una cota de déficit conocida, e incorporar calendarios históricos anonimizados si están disponibles.

## 9. Reproducción y archivos

Desde la raíz del repositorio en Windows con Python 3.11 o posterior. Para replicar las trazas de esta máquina se utilizó CPython 3.14.7 de 64 bits y se fija `PYTHONHASHSEED=0` en los procesos hijos. Cada destino debe ser un directorio nuevo.

```powershell
python -m studies.performance.medir --fase piloto-s --salida output/bench-piloto-s --presupuesto 25
python -m studies.performance.medir --fase piloto-escala --salida output/bench-piloto-escala --presupuesto 135
python -m studies.performance.medir --fase bateria --salida output/bench-bateria --presupuesto 720
python -m studies.performance.medir --fase perfil --salida output/bench-perfil --presupuesto 145
python -m studies.performance.medir --fase perfil --plan studies/performance/plan_perfil_cpu.json --salida output/bench-perfil-cpu --presupuesto 30
```

Los comandos perfilan la revisión desde la que se ejecutan. Si un perfil alcanza su límite, el banco devuelve código 1 y el JSON conserva su estado junto con el de los perfiles completos. Los perfiles originales están archivados en los directorios indicados abajo.

Se comprobó la correspondencia de filas entre CSV y JSON, la monotonía de la clave por semilla, la suma del desglose blando, las huellas del motor y la lectura de los cuatro perfiles con `pstats`. La suite del repositorio pasó sus 35 pruebas mediante `python -m unittest discover -s tests -q`.

- [Batería en CSV](datos/bateria/resultados.csv) y [JSON con metadatos, historial, máximos y agregados](datos/bateria/resultados.json).
- [Perfiles de pared en JSON](datos/perfil/resultados.json) y [perfil complementario con reloj CPU](datos/perfil-cpu/resultados.json). Los archivos `.prof` de ambos directorios se pueden abrir con `python -m pstats ruta/al/archivo.prof`.
- [Script de ejecución](medir.py) y [límites de recursos](recursos.py).

## 10. Primera implementación y comparación por fases

Se repitieron los pilotos anteriores con semilla 41, CPython 3.14.7 y el supervisor del estudio. La fase 0 corresponde al motor de referencia y la fase 1 incorpora preprocesado, reutilización del recuento duro en reparación y caché de población. Cada celda de rendimiento muestra fase 0 → fase 1. Los tiempos corresponden a una ejecución por configuración.

| Piloto (población, generaciones tras G0) | G0, s | Media G1+, s | Llamadas totales | Desde reparación | Pico, MiB | Fitness final en ambas fases |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| S (3, 4) | 0,911 → 0,297 | 0,511 → 0,134 | 2.742 → 1.478 | 2.727 → 1.467 | 20,89 → 20,80 | (0, 122,271605) |
| M (2, 1) | 14,540 → 4,379 | 4,881 → 1,298 | 4.083 → 2.350 | 4.079 → 2.347 | 21,04 → 21,37 | (0, 546,622166) |
| L (2, 0) | 73,108 → 22,297 | — | 6.689 → 3.904 | 6.687 → 3.902 | 21,54 → 21,45 | (0, 1.222,429141) |

En L, los dos individuos de G0 requirieron **3.343,5 → 1.951 evaluaciones completas por reparación** en promedio. Las tres trazas por generación, el desglose blando final y la cobertura coincidieron exactamente. Los JSON conservan las configuraciones, los valores sin redondear y las huellas del código. [S base](datos/fase0-s/resultados.json) · [S optimizado](datos/fase1-s/resultados.json) · [M y L base](datos/fase0-escala/resultados.json) · [M y L optimizados](datos/fase1-escala/resultados.json)

**Equivalencia de la reparación.** El cuadrante vacío tiene una infracción por plaza. El evaluador cuenta las infracciones de historial únicamente cuando afectan a asignaciones actuales. Una inserción rellena una sola vacante, por lo que la primera infracción adicional basta para impedir una mejora estricta. Por inducción, el estado aceptado solo contiene infracciones de cobertura. Un solapamiento con un turno ya asignado permite descartar el intento. En los demás intentos se consulta el oráculo sobre la lista provisional, que solo se modifica nuevamente cuando ha terminado la evaluación. Al aceptar se guarda el recuento devuelto y al rechazar se restaura la vacante. La comparación conserva el criterio estricto original.

**Datos compartidos.** Cada turno conserva su inicio, fin, clasificación nocturna y tramos civiles. La instancia conserva sus plazas, los candidatos en el orden de la plantilla y los rangos de solapamiento. Para cada turno ordenado por inicio e identificador, la búsqueda binaria del primer inicio igual o posterior a su fin delimita los solapamientos posteriores, incluidas las guardias que contienen otros turnos. Se baraja una copia privada de los candidatos en cada visita. La caché de evaluaciones usa la tupla completa como clave y contiene como máximo una población de cromosomas distintos. Al formar otra generación solo se retienen las evaluaciones de las élites. Los torneos consultan las puntuaciones de la población.

**Verificación.** En cada fase pasaron 37 pruebas de Python y cuatro recorridos de navegador. La suite fija el cromosoma, la traza y las penalizaciones de la instancia semanal. Una comparación diferencial con 60 semillas reproduce también el estado del generador aleatorio tras reparar en el cambio de año, con guardia, historial, noche y cobertura múltiple. El cuerpo de `calcular_fitness` conserva las reglas y los diagnósticos de referencia. El siguiente punto de comparación para el verificador incremental son las 1.951 consultas completas por reparación de L. La recalibración de operadores requiere medir calidad a tiempo fijo y con varias semillas.
## 11. Verificación incremental en reparación (fase 2)

El motor conserva por persona los inicios ordenados y los instantes de disponibilidad tras el descanso correspondiente a cada turno. Para una inserción, cuenta los predecesores que aún están ocupados y los sucesores que empiezan antes de que la persona vuelva a estar disponible. Los dos conjuntos son disjuntos y contienen exactamente las parejas nuevas que examinaría el oráculo. Las búsquedas cuestan O(log k) para k turnos de la persona. Insertar en las listas de Python cuesta hasta O(k). El historial participa en estas consultas, incluso si contiene turnos solapados entre sí.

Cada inserción elimina una vacante. El resto de su delta duro se obtiene de la persona afectada. El estado compara los topes de los períodos tocados antes y después, respeta el margen de 1e-9 del oráculo y acumula los tramos en orden cronológico. Una fecha añadida solo puede modificar su racha y la parte contigua que la sigue. Los días y noches históricos cuentan para la longitud y los días actuales determinan qué excesos se penalizan. El estado actualiza también las preferencias de las fechas tocadas y los totales de horas, noches y festivos. La desviación media de equidad se materializa bajo demanda. Cada intento registra sus modificaciones y puede revertirlas en orden inverso, restaurando los valores previos, incluidos los flotantes.

### Pilotos emparejados, semilla 41

| Escenario | G0 fase 1 → 2 (s) | G1+ fase 1 → 2 (s) | Llamadas completas desde reparación | Llamadas de población fase 2 | Pico fase 1 → 2 (MiB) |
| --- | ---: | ---: | ---: | ---: | ---: |
| S | 0,297 → 0,024 | 0,134 → 0,011 | 1.467 → 0 | 11 | 20,80 → 20,88 |
| M | 4,379 → 0,092 | 1,298 → 0,031 | 2.347 → 0 | 3 | 21,37 → 22,13 |
| L | 22,297 → 0,251 | Solo G0 | 3.902 → 0 | 2 | 21,45 → 23,85 |

Los tres pilotos coincidieron con la fase 1 en configuración, fitness de cada generación, cobertura, infracciones y desglose blando final. En L se pasó de 73,108 s en la fase 0 a 0,251 s en la fase 2 para dos individuos iniciales. [Piloto S](datos/fase2-s/resultados.json) · [Pilotos M y L](datos/fase2-escala/resultados.json)

### Equivalencia y batería de cinco semillas

Pasaron 39 pruebas de Python y cuatro recorridos de navegador. El test diferencial comprueba 4.440 estados en 120 escenarios aleatorios reproducibles (estado vacío, 18 inserciones y sus 18 reversiones por escenario). Incluye asignaciones inválidas simultáneas, historial, guardias, medianoche y cambios de semana ISO, mes y año. Exige igualdad entera del recuento duro y compara los cuatro componentes blandos a nueve decimales. La prueba de reparación de la fase 0 conserva además el cuadrante y el estado del generador aleatorio en sus 60 semillas. [Pruebas de deltas](../../tests/test_incremental.py)

La batería completó 15/15 ejecuciones con cobertura completa. Cada traza de fitness y cada desglose final coincidió exactamente con la ejecución original de igual escenario y semilla. En L, sobre cinco semillas, G0 tardó 0,272 s de media frente a 72,84 s en la batería original, y G1 tardó 0,106 s frente a 26,82 s. El pico medio en L pasó de 21,44 a 23,74 MiB. Estos tiempos corresponden a la población de dos individuos del plan medido. [Batería fase 2](datos/fase2-bateria/resultados.json) · [Batería original](datos/bateria/resultados.json)
## 12. Priorización dinámica e intercambios locales (fase 3)

La estrategia `mrv` elige la plaza con menos candidatos admisibles en el cuadrante parcial. Agrupa plazas idénticas de un turno y usa la permutación de la semilla para desempatar. Tras cada inserción, solo el calendario de la persona elegida puede cambiar la admisibilidad de esa persona en otros turnos. Las candidaturas se comprueban con inserciones reversibles. Las plazas con dominio vacío pasan a reparación local. Para cubrir una vacante se intenta trasladar A desde otra plaza y asignar B al puesto original de A. Se reconstruye únicamente el calendario del donante. Una cadena fallida recupera las asignaciones y contadores previos. La búsqueda explora hasta 48 plazas donantes por vacante, con comprobaciones de cancelación.

Por defecto, `adaptativa` comienza con la construcción rápida de fase 2, intenta intercambios si quedan huecos y recurre a la construcción MRV si persisten. Entre dos propuestas parciales selecciona por faltas duras y después por coste blando. La opción `aleatoria` reproduce la fase 2. La estrategia se selecciona en Configuración, con `--reparacion` en la CLI o mediante `configuracion.reparacion` en JSON. Una semilla reproduce cada estrategia a igual configuración y entorno.

### Cobertura en instancias ajustadas

Se evaluó una construcción por estrategia y semilla (42–46) en dos escenarios de 59 plazas. Las asignaciones ocupadas cumplieron las reglas duras.

| Escenario | Fase 2, vacantes por semilla | Adaptativa | MRV desde el inicio |
| --- | --- | --- | --- |
| UCI con refuerzo | 2, 3, 3, 3, 1 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| UCI con baja | 4, 3, 5, 3, 3 | 1, 1, 1, 1, 1 | 1, 1, 1, 1, 1 |

En UCI con baja la plaza renal G12 del 8 de octubre de 2026 carece de candidatos compatibles por competencias y disponibilidad. Esto impone una vacante como mínimo. Ambas estrategias nuevas alcanzaron esa cota. En UCI con refuerzo la adaptativa alcanzó cobertura completa en 43 ms de media y MRV en 41 ms en esta prueba de una construcción.

Con un segundo de pared por método y semilla se comparó el AG (población 4, élite 1, hasta 10 generaciones por arranque) con construcción aleatoria repetida, ambos con reparación adaptativa. Se puntuaron solo cuadrantes evaluados antes del corte. En UCI con refuerzo ambos obtuvieron 5/5 factibles. El AG obtuvo coste blando medio 128,66 y cumplió el 48,2 % de preferencias, frente a 152,04 y 41,2 % para construcción repetida. La primera solución puntuada como factible llegó a los 161 ms y 47 ms de media, respectivamente (el AG puntúa después de construir la población inicial). En UCI con baja los dos métodos terminaron con una vacante en todas las semillas. La carga del equipo afecta al número de evaluaciones que caben en un segundo. [Datos individuales](datos/fase3-uci.json) · [Experimento reproducible](comparar_reparacion.py)

### Coste en la batería de escala

La estrategia adaptativa completó los 15 casos con cobertura completa y cero llamadas al fitness completo desde reparación. La tabla compara el tiempo medio del AG y el coste blando final sobre las mismas cinco semillas.

| Escenario | Tiempo AG fase 2 → 3 (s) | Coste blando fase 2 → 3 | Pico medio fase 3 (MiB) |
| --- | ---: | ---: | ---: |
| S | 0,224 → 0,228 | 101,30 → 99,41 | 21,39 |
| M | 0,196 → 0,186 | 527,68 → 527,68 | 22,38 |
| L | 0,378 → 0,352 | 1.235,23 → 1.235,23 | 23,66 |

Se ejecutó además MRV desde el inicio con semilla 42 y los mismos presupuestos genéticos. En L, MRV tardó 11,00 s de AG con coste blando 1.261,13 y la adaptativa obtuvo 1.207,47 en menos de medio segundo. Esta medición motivó reservar el cálculo de todos los dominios para los casos con vacantes en la configuración predeterminada. [Batería adaptativa](datos/fase3-bateria/resultados.json) · [Prueba de MRV](datos/fase3-mrv/resultados.json)

Pasaron 43 pruebas de Python y cuatro recorridos de navegador. Las pruebas contrastan la elección MRV y su dominio con enumeración exhaustiva del oráculo en un caso semanal, comprueban la recuperación de una plaza especializada mediante intercambio, la reversión tras un relevo imposible y la reproducibilidad. [Pruebas de fase 3](../../tests/test_mrv.py)

## 13. Validación final y comparativa de impacto (fase 4)

El 25 de noviembre de 2026 se repitieron los pilotos y la batería con el motor del commit `61d3236`, CPython 3.14.7 y el Ryzen 7 5700X de la línea base. Las 15 ejecuciones finales cubrieron todas las plazas con cero incumplimientos duros. El tiempo de pared de la batería, incluido el arranque de los procesos, pasó de **685,21 a 10,73 s** (63,9 veces más rápida). Los tiempos siguientes son de cálculo dentro del motor, salvo donde se indica tiempo de pared.

### Qué aportó cada fase

El piloto L permite aislar las intervenciones con la misma semilla 41, dos individuos y parada en G0. El recuento de llamadas corresponde a las dos reparaciones juntas.

| Motor en el piloto L | G0 (s) | Llamadas completas desde reparación | Cambio que se mide |
| --- | ---: | ---: | --- |
| Fase 0 | 73,108 | 6.687 | Construcción de referencia |
| Fase 1 | 22,297 | 3.902 | Datos de turno precalculados, descarte de solapamientos y reutilización de evaluaciones |
| Fase 2 | 0,251 | 0 | Comprobación incremental y reversión por persona |
| Fase 3, repetida en fase 4 | 0,256 | 0 | Estrategia adaptativa con intercambios y MRV si persisten vacantes |

En las cuatro filas, el piloto L terminó con la misma clave (0 incumplimientos duros y coste blando 1.222,429141 redondeado). La mayor reducción de tiempo procede de sustituir las consultas completas dentro de la reparación. La aportación adicional de la fase 3 fue de cobertura en instancias ajustadas. En la prueba de una construcción por semilla de la sección 12, UCI con refuerzo pasó de 0/5 a 5/5 cuadrantes completos. UCI con baja alcanzó en 5/5 semillas el mínimo demostrable de una vacante. [Piloto final S](datos/fase4-s/resultados.json) · [Pilotos finales M y L](datos/fase4-escala/resultados.json)

### Batería completa antes y después

Medias sobre las semillas 42–46, emparejadas por escenario, con igual población y límite de generaciones. La memoria es el pico de memoria comprometida de cada proceso, promediado entre semillas. La columna de llamadas cuenta todas las consultas al oráculo originadas en reparación durante una ejecución. El coste blando se minimiza entre cuadrantes con igual número de incumplimientos duros.

| Escenario (población, generaciones tras G0) | G0 (s) | Generación posterior (s) | AG total (s) | Llamadas desde reparación | Pico (MiB) | Coste blando final |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| S (5, 9) | 1,247 → 0,036 | 0,831 → 0,022 | 8,723 → 0,229 | 9.929,4 → 0 | 20,93 → 21,29 | 101,30 → 99,41 |
| M (2, 3) | 12,862 → 0,090 | 4,802 → 0,032 | 27,268 → 0,185 | 6.393 → 0 | 21,06 → 22,47 | 527,68 → 527,68 |
| L (2, 1) | 72,840 → 0,254 | 26,819 → 0,095 | 99,659 → 0,349 | 9.516 → 0 | 21,44 → 23,91 | 1.235,23 → 1.235,23 |

En L, G0 fue unas **287 veces más rápida**, con 2,47 MiB adicionales de pico medio. En la batería final se siguió invocando el evaluador oficial para puntuar la población (41, 5 y 3 llamadas de media por ejecución en S, M y L). En M y L cada semilla reprodujo el coste final original. En S mejoraron las semillas 42, 43 y 46 y empeoraron 44 y 45. La mejora media de 1,89 puntos en S corresponde a estas cinco semillas sobre una instancia. [Batería original](datos/bateria/resultados.json) · [Batería final en JSON](datos/fase4-bateria/resultados.json) · [CSV final](datos/fase4-bateria/resultados.csv)

### Equivalencia, reproducción y siguiente experimento

Se verificaron los escenarios frente a la batería original y las 15 trazas originales frente a la fase 2. Para la repetición final coincidieron con la fase 3 el plan, las huellas del código medido, las configuraciones por semilla, las claves de todas las generaciones, los desgloses finales y los recuentos de llamadas. Se contrastaron los 15 tiempos del AG del CSV con sus filas JSON. Volvieron a pasar las 43 pruebas de Python y los cuatro recorridos de Chromium. La suite incluye la comparación de 4.440 estados incrementales con el oráculo y la enumeración independiente de candidatos de MRV.

Para reproducir la batería desde la raíz, usar un directorio de salida nuevo.

```powershell
python -m studies.performance.medir --fase bateria --plan studies/performance/plan.json --salida output/validacion-final --presupuesto 720
```

**Siguiente experimento recomendado.** Recalibrar la búsqueda con un mismo presupuesto de pared por método, instancia y semilla. Comparar poblaciones 2, 4 y 8 con torneos menores que la población y probar el efecto de la mutación por separado. Usar construcción repetida con la misma reparación como referencia. Registrar primero cobertura y tiempo hasta el primer cuadrante factible, y después coste blando y preferencias entre los factibles al vencer el plazo. Reservar otras instancias y semillas para validar la configuración elegida. El punto de partida mensual y de estrés son las poblaciones de dos individuos efectivamente medidas aquí.
