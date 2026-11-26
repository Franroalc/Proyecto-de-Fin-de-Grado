# 07. Pruebas y evaluación

[Índice](README.md) · [Algoritmo](04_algoritmo_genetico.md)

## Verificación automatizada

Desde la raíz del repositorio.

```powershell
python -m unittest discover -s tests -v
python -m unittest discover -s tests -p "test_incremental.py" -v
python -m unittest discover -s tests -p "test_mrv.py" -v
python -m unittest discover -s tests -p "test_planificador.py" -k equivalente -v
npm --prefix app/frontend exec -- playwright install chromium --only-shell
npm --prefix app/frontend run build
npm --prefix app/frontend run test:e2e
```

| Suite | Casos | Qué comprueba |
| --- | ---: | --- |
| [`test_planificador.py`](../../tests/test_planificador.py) | 31 | Dominio, validación, operadores, CLI, trazas reproducibles y equivalencia de reparación en fronteras de calendario. |
| [`test_incremental.py`](../../tests/test_incremental.py) | 2 | 4.440 estados de 120 escenarios reproducibles: estado inicial, 18 inserciones y 18 reversiones por escenario. Compara el recuento duro exacto y los cuatro términos blandos a nueve decimales. Añade un caso de descanso exacto y conflicto con un intervalo no adyacente. |
| [`test_mrv.py`](../../tests/test_mrv.py) | 4 | Contrasta los dominios dinámicos con una enumeración mediante `calcular_fitness`. Comprueba reubicación de especialistas, reversión del intercambio fallido y reproducibilidad de las estrategias. |
| [`test_api.py`](../../tests/test_api.py) | 6 | API HTTP en un puerto local, validación, bloqueo, cancelación, plazo y reutilización del motor. |
| [Playwright](../../app/frontend/e2e/) | 4 | Recorridos en Chromium sobre el frontend compilado, con servidor local en el puerto 18765. |

La prueba de frontera de `test_planificador.py` compara el cromosoma reparado
y el estado del generador aleatorio con la reparación histórica de referencia
en 60 semillas. Los tests diferenciales comprueban el evaluador incremental.
La batería por fases comprueba además la evolución del algoritmo completo.

## Batería S/M/L y perfiles

El banco de rendimiento ejecuta un proceso de cálculo por caso y registra
tiempo de pared, tiempo del AG, intervalos por generación, llamadas al
evaluador completo, pico de memoria comprometida y calidad. Antes de medir,
verifica con el oráculo un cuadrante testigo por escenario. El testigo
permanece fuera de la población.

| Escenario | Días / profesionales / plazas | Población / generaciones tras G0 / torneo | Plazo por caso (s) |
| --- | --- | --- | ---: |
| S | 14 / 18 / 112 | 5 / 9 / 3 | 25 |
| M | 28 / 42 / 528 | 2 / 3 / 1 | 45 |
| L | 35 / 80 / 1.220 | 2 / 1 / 1 | 115 |

El [plan](../../studies/performance/plan.json) usa las semillas 42 a 46 por
escenario. El banco fija una élite y toma de `ConfiguracionAG` los valores
predeterminados de cruce, mutación y paciencia. La fase final usa reparación
`adaptativa`. Windows debe disponer de al menos 4 GiB de RAM libre y 4 GiB
de memoria comprometible. El supervisor impone un límite de 512 MiB de
memoria comprometida por proceso de cálculo.

```powershell
python -m studies.performance.medir --fase piloto-s --salida output/rendimiento-piloto --presupuesto 25
python -m studies.performance.medir --fase bateria --plan studies/performance/plan.json --salida output/validacion-final --presupuesto 720
python -m studies.performance.medir --fase perfil --plan studies/performance/plan.json --salida output/perfiles --presupuesto 720
```

Cada comando requiere un directorio de salida nuevo. Escribe `resultados.json`
con entorno, huellas, parámetros y trazas, y `resultados.csv` para análisis.
El perfilado guarda además archivos `.prof`. Repetir la batería en la revisión
actual mide el motor actual. Cada comparación histórica usa los resultados
archivados de la revisión que corresponda.

La batería final y la original completaron 15 ejecuciones cada una con
cobertura total. Las 15 trazas originales coincidieron con las de la fase 2
(reparación incremental en orden aleatorio). La fase final repitió las
trazas de la fase 3 (reparación adaptativa). En L el tiempo medio del AG
pasó de 99,659 a 0,349 s, con la misma clave final por semilla. La
[comparativa S/M/L](../../studies/performance/INFORME_RENDIMIENTO.md#batería-completa-antes-y-después)
desglosa tiempos, memoria, llamadas y coste blando.
[CSV original](../../studies/performance/datos/bateria/resultados.csv) ·
[CSV final](../../studies/performance/datos/fase4-bateria/resultados.csv)

## Calidad y escala con otros escenarios

```powershell
New-Item -ItemType Directory -Force output | Out-Null
python -m studies.quality.scripts.evaluar > output/calidad-base.csv
python -m studies.quality.scripts.evaluar --exigentes > output/calidad-exigentes.csv
python -m studies.quality.scripts.medir_escala > output/escala.csv
```

El estudio semanal compara búsqueda genética y construcción repetida con el
mismo número de cuadrantes construidos. El de escala cruza horizontes de
7, 30 y 365 días con 8 y 32 profesionales. Los CSV publicados corresponden
a las versiones que se midieron. Los comandos actuales usan la reparación
adaptativa. [Instancias, protocolo y resultados de calidad](../../studies/quality/README.md)

La [verificación semanal archivada](evidencias/verificacion.json) y su
[cuadrante con semilla 42](evidencias/cuadrante_semilla42.json) son evidencia
histórica. Las [pruebas con participantes](10_validacion_interfaz.md)
siguen como protocolo de uso.
