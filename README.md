# Turnia · Planificación de enfermería de urgencias

Turnia genera cuadrantes a partir de la demanda, la plantilla, sus contratos,
disponibilidad, competencias e historial. El prototipo se ejecuta localmente
desde la CLI o una interfaz React. El modelo se plantea para el contexto del
Servicio Andaluz de Salud (SAS) y los datos de demostración son ficticios.
El perfil de reglas de cada centro requiere validación propia.

## Ejecutar

Desde la raíz del repositorio, con Python 3.11 o posterior. El backend utiliza
la biblioteca estándar.

```powershell
python -m app.backend --semilla 42 --reparacion adaptativa --salida output/cuadrante.json
python -m app.backend --help
```

La primera orden lee [el ejemplo semanal](examples/urgencias_semana.json), con
ocho profesionales y 21 plazas. El JSON de salida incluye asignaciones,
calendario, diagnóstico, coste desglosado y evolución. La CLI devuelve
`0` si encuentra un cuadrante factible, `1` si devuelve una propuesta con
incumplimientos y `2` si hay un error de entrada, configuración o archivos.

Para usar la interfaz, instala las dependencias web con Node.js y npm, compila
y abre [Turnia en el puerto 8000](http://127.0.0.1:8000).

```powershell
npm --prefix app/frontend ci
npm --prefix app/frontend run build
python -m app.backend.server
```

La interfaz permite editar datos, seguir o cancelar la búsqueda y descargar el
calendario como PDF semanal o ZIP. Consulta la [guía de la interfaz](app/frontend/README.md).

## Cómo funciona

```text
JSON (CLI o API) → problema y datos precalculados → población inicial (G0)
       → evaluación completa con caché → torneo, cruce, mutación y reparación
       → siguiente generación con élite → mejor cuadrante y diagnóstico
```

Cada gen representa una plaza de cobertura y contiene el ID de un profesional
o `null`. Las restricciones duras comprenden cobertura, disponibilidad,
competencias, solapamientos, descansos, límites contractuales y rachas. Las
blandas penalizan preferencias incumplidas y el desequilibrio en horas, noches
y festivos. El algoritmo minimiza primero el número de incumplimientos duros y,
en caso de empate, el coste blando.

La reparación reutiliza plazas, tramos de turno y candidatos estáticos.
Comprueba inserciones con un estado incremental por profesional y revierte
las rechazadas. La estrategia predeterminada prueba el orden aleatorio y
rescata vacantes mediante intercambios locales y, si persisten, una
reconstrucción que prioriza las plazas con menos candidatos viables (MRV).
`calcular_fitness` puntúa la población y proporciona la evaluación del
resultado. La caché reutiliza evaluaciones de cromosomas idénticos dentro de
la generación y conserva las de la élite al pasar a la siguiente.

La búsqueda para por límite de generaciones, falta de mejora o clave
`(0, 0)`. La factibilidad se refiere a las reglas y al historial aportados.
Una propuesta con vacantes indica que la búsqueda terminó sin cobertura
completa. Véanse el [modelo](documents/development/03_modelo_y_restricciones.md)
y el [flujo del algoritmo](documents/development/04_algoritmo_genetico.md).

## Pruebas y benchmarks

```powershell
python -m unittest discover -s tests -v
npm --prefix app/frontend exec -- playwright install chromium --only-shell
npm --prefix app/frontend run build
npm --prefix app/frontend run test:e2e
python -m studies.performance.medir --fase piloto-s --salida output/rendimiento-piloto --presupuesto 25
```

La suite Python incluye equivalencia entre el evaluador incremental y el
oráculo, comprobación de MRV y pruebas de CLI y API. Playwright prueba cuatro
recorridos en Chromium. El benchmark de rendimiento requiere Windows,
al menos 4 GiB disponibles de RAM y de memoria comprometible antes de cada
ejecución y un directorio de salida nuevo. La [guía de pruebas](documents/development/07_pruebas_y_evaluacion.md)
incluye la batería S/M/L y el perfilado.

## Repositorio

| Ruta | Contenido |
| --- | --- |
| `app/backend/domain/` | Modelo, precalculados y evaluación completa |
| `app/backend/algorithm/` | Bucle evolutivo, operadores y reparación incremental |
| `app/backend/io/` | Entrada y salida JSON y recuperación de ejecuciones |
| `app/frontend/`, `examples/`, `tests/` | Interfaz y pruebas de navegador, entrada de ejemplo y pruebas Python |
| [`documents/development/`](documents/development/README.md) | Guía técnica, manual y evidencias |
| [`documents/memory/`](documents/memory/main.tex) | Memoria del TFG en LaTeX |
| [`studies/quality/`](studies/quality/README.md) | Comparaciones de calidad y escala histórica |
| [`studies/performance/`](studies/performance/INFORME_RENDIMIENTO.md) | Planes de medición, perfiles y resultados por fases |

Los títulos de commit se escriben en inglés con formato `tipo: descripción`,
por ejemplo `docs: explain benchmark commands`.
