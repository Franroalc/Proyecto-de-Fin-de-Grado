# Planificación de enfermería de urgencias del SAS

Turnia genera cuadrantes de enfermería a partir de la demanda de cobertura, la
plantilla, su disponibilidad, los contratos y las reglas del centro. El problema
puede prepararse en la interfaz web o en un archivo JSON.

La CLI y la API HTTP convierten la entrada JSON al mismo modelo de dominio. El
algoritmo genético construye y compara cuadrantes con el evaluador de
restricciones. El resultado se exporta como JSON y Turnia permite consultar el
calendario por semanas y descargarlo como PDF o ZIP.

## Requisitos e instalación

Ejecuta los comandos de PowerShell desde la raíz del repositorio, donde están
`pyproject.toml` y `app/`.

- Python 3.11 o superior. La CLI, la API y los estudios de calidad usan la
  biblioteca estándar y se ejecutan directamente desde el repositorio.
- Node.js 20 o 22 en adelante y npm para compilar el frontend y ejecutar Playwright.
- El estudio de rendimiento requiere Windows y al menos 4 GiB libres de RAM y
  de memoria comprometible antes de cada ejecución.

Instala las dependencias web fijadas en el archivo de bloqueo y compila la interfaz.

```powershell
npm --prefix app/frontend ci
npm --prefix app/frontend run build
```

## Ejecutar por línea de comandos

```powershell
python -m app.backend --semilla 42 --salida output/cuadrante.json
python -m app.backend --help
```

La primera orden lee `examples/urgencias_semana.json` y escribe el resultado
en `output/cuadrante.json`. El ejemplo ficticio incluye ocho enfermeros y 21
plazas de mañana, tarde y noche para una semana.

Usa `--entrada` para indicar otro archivo y las opciones de la CLI para ajustar
los parámetros de búsqueda.

```powershell
python -m app.backend --entrada examples/urgencias_semana.json --salida output/cuadrante.json --poblacion 30 --generaciones 50 --elitismo 2 --torneo 3 --cruce 0.85 --mutacion 0.08 --paciencia 15 --semilla 42
```

Códigos de salida: `0` calendario factible, `1` no se encontró solución factible,
`2` entrada/configuración/archivo inválido. Los casos sin solución encontrada
también exportan su diagnóstico. No se afirma que sean matemáticamente imposibles.
La misma entrada, configuración y semilla reproducen el cromosoma y su evolución
en el mismo entorno; el tiempo de ejecución varía.

## Ejecutar la aplicación web

```powershell
python -m app.backend.server
```

Abre [Turnia en el puerto 8000](http://127.0.0.1:8000) tras compilar la interfaz.
Puedes editar la entrada, seguir el progreso de la búsqueda, cancelarla y
exportar el cuadrante. Para desarrollo con Vite y detalles de la API, consulta
la [guía del frontend](app/frontend/README.md).

## Ejecutar las pruebas

```powershell
python -m unittest discover -s tests -v
npm --prefix app/frontend exec -- playwright install chromium --only-shell
npm --prefix app/frontend run build
npm --prefix app/frontend run test:e2e
```

`unittest` cubre el dominio, el algoritmo, la CLI y la API HTTP local.
Playwright arranca el servidor en el puerto 18765 y prueba los recorridos en
Chromium sobre la versión compilada.

## Ejecutar los estudios

```powershell
New-Item -ItemType Directory -Force output | Out-Null
python -m studies.quality.scripts.evaluar > output/calidad-base.csv
python -m studies.quality.scripts.evaluar --exigentes > output/calidad-exigentes.csv
python -m studies.quality.scripts.medir_escala > output/escala.csv
python -m studies.performance.medir --fase piloto-s --salida output/rendimiento-piloto --presupuesto 25
```

Las tres primeras mediciones emiten CSV. La última escribe CSV y JSON en un
directorio de salida nuevo. Los escenarios y presupuestos se describen en la
[guía de calidad y escala](studies/quality/README.md) y las fases de batería
y perfilado en el [informe de rendimiento](studies/performance/INFORME_RENDIMIENTO.md).

## Estructura

```text
app/
  backend/
    algorithm/            Búsqueda y operadores genéticos
      genetic_algorithm.py  Configuración, evolución, elitismo y parada
      operators.py           Inicialización, torneo, cruce, mutación y reparación
    domain/               Entidades y reglas de planificación
      models.py             Modelo e invariantes
      fitness.py            Restricciones, coste y estados diarios
    io/                   Adaptadores JSON
      serialization.py      Problemas de entrada y resultados de salida
      recuperacion.py       Reconstrucción de ejecuciones guardadas
    __init__.py           API Python del paquete
    __main__.py, main.py  Entrada y argumentos de la CLI
    server.py, trabajos.py  API local, archivos web y control de trabajos
  frontend/
    src/                  Interfaz React, calendarios y exportación
    e2e/                  Pruebas de navegador con Playwright
examples/
  urgencias_semana.json   Datos ficticios y política de demostración
tests/
  test_planificador.py    Pruebas unitarias y de integración
  test_api.py             Pruebas del contrato HTTP con servidor real
documents/
  development/            Guía técnica, trazabilidad y evidencias de verificación
  considerations/         Propuesta y enunciado originales
  memory/                 Fuentes LaTeX de la memoria
  references/             Bibliografía y manuales
studies/
  quality/                Comparación de métodos y estudio de escala
    scripts/                Generadores y comandos de medición
    scenarios/json/         Instancias importables
    results/                CSV históricos
  performance/            Banco de rendimiento, planes e informe
    datos/                  Resultados y perfiles históricos
output/                   Salida temporal de la aplicación, excluida de Git
pyproject.toml            Metadatos y requisitos del paquete Python
```

La [guía técnica de implementación](documents/development/README.md) detalla
arquitectura, dominio, algoritmo, contratos JSON/HTTP, interfaz y pruebas. La
[guía de redacción](documents/development/09_guia_para_la_memoria.md) relaciona
estos documentos con los capítulos de la memoria.

## Modelo de entrada

Consultar el JSON de ejemplo para el contrato completo. Las claves principales son:

| Campo | Contenido |
| --- | --- |
| `inicio`, `fin` | Fechas ISO inclusivas del horizonte; los turnos comienzan dentro de él |
| `enfermeros` | ID estable de texto, nombre, contrato, ausencias, preferencias y competencias |
| `turnos` | ID único, fecha, tipo, hora de inicio, duración, cobertura mínima y competencias |
| `restricciones` | Descansos, límites de rachas y pesos de preferencias/equidad |
| `historial` | Asignaciones fijas anteriores al horizonte, con `enfermero_id` y un objeto `turno` |

Los límites contractuales semanales, mensuales y anuales son **horas máximas
efectivas de cada persona**, ya ajustadas a su contrato. `null` desactiva ese
límite. `fraccion_jornada` se utiliza para equilibrar la carga relativa; no vuelve
a multiplicar dichos máximos. `max_turnos_periodo` limita los turnos que comienzan
dentro del horizonte.

Las ausencias son intervalos de días completos con extremos inclusivos y se
consideran ya autorizadas. Una noche que entra en el primer día de ausencia está
bloqueada aunque comience el día anterior. Las preferencias son blandas: una
fecha, un tipo M/T/N/G12/G24/S/D y un peso no negativo.

Cada plaza de cobertura genera un gen: ID de enfermero o `null` si queda vacante.
Los IDs no se interpretan como posiciones de una lista. Una persona no puede
cubrir dos plazas simultáneas del mismo turno. Una cobertura cero es válida.
No se asignan plazas adicionales por encima de la cobertura indicada.

## Restricciones implementadas

- Cobertura, ausencia, competencias y ausencia de solapamientos.
- Descanso entre intervalos reales, con parámetros específicos tras noche y G24.
- Máximos de horas por semana ISO, mes natural y año natural.
- Máximo de turnos del horizonte, noches consecutivas y días con trabajo consecutivos.
- Preferencias personales y equidad en horas, noches y festivos, ponderadas por jornada.

Las noches y guardias se dividen por medianoches para computar las horas en cada
semana/mes/año. Los límites horarios son topes del período natural configurado;
no son promedios semestrales ni límites de ventanas móviles.

Los días consecutivos cuentan cualquier día con horas efectivamente trabajadas,
incluido el saliente. Las noches consecutivas se cuentan por fecha de inicio.
Una guardia cuenta como noche solo si `cuenta_como_noche` es `true`; N siempre
cuenta. Los festivos se marcan expresamente por turno; no se infieren de domingos
ni de un calendario autonómico o municipal.

El calendario devuelve los tipos que comienzan cada día. Si no comienza ninguno,
devuelve S cuando continúa un turno del día anterior, y D en otro caso. S no
representa un día completamente libre ni es una asignación adicional. Las
ausencias se conservan en la entrada; la vista de salida utiliza S/D para días
sin nuevos turnos.

## Algoritmo

1. Construcción aleatoria con asignación equilibrada y comprobación de viabilidad.
2. Evaluación de cada individuo mediante la pareja `(infracciones duras, coste blando)`.
3. Selección por torneo y cruce de un punto, con tratamiento de cero/un gen.
4. Mutación de asignaciones y reparación constructiva de cada descendiente.
5. Conservación de los mejores individuos mediante elitismo.
6. Parada por generaciones, falta de mejora (`paciencia`) o coste `(0, 0)`.

La ordenación es lexicográfica: ninguna mejora blanda compensa una infracción
dura. La reparación conserva genes viables e intenta rellenar huecos, sin
introducir nuevos conflictos. Puede quedarse en una solución parcial. No es un
solucionador exacto ni garantiza el óptimo global o encontrar todo caso factible.

El resultado incluye estado, asignaciones, calendario por enfermero, configuración,
diagnóstico detallado, desglose de penalizaciones, evolución y tiempo de cómputo.

## Alcance y supuestos

**Los horarios y límites de demostración no constituyen un perfil normativo SAS
validado.** La propuesta proporciona familias de restricciones pero no todos los
valores del centro. Los valores por defecto de descansos y rachas son parámetros
iniciales de desarrollo. La trazabilidad y las decisiones pendientes están en
`documents/development/requisitos_y_decisiones.md`.

Para evaluar descansos y rachas al inicio hay que aportar los turnos anteriores
pertinentes. Para topes mensuales/anuales hay que incluir todas las horas previas
del período mediante `historial`. Sin ese historial, la factibilidad se refiere
solo a los datos suministrados. Las infracciones exclusivamente históricas no se
optimizan; el historial se considera fijo. El turno final puede acabar al día
siguiente del horizonte y se computa completo; sus efectos sobre la siguiente
planificación se trasladan a través del historial.

Pendiente para fases posteriores: validación del perfil del centro, descanso
semanal por ventanas y descansos compensatorios, cómputos retribuidos de permisos,
reglas específicas de rotación y libranzas, cambios de hora y persistencia.
Esta versión utiliza horas civiles locales sin zona horaria y
no contabiliza ajustes de horario de verano. El informe de rendimiento registra
mediciones mensuales y anuales y localiza el coste de la evaluación y la reparación.

## Convención de commits

Los títulos de commit se escriben en inglés con el formato `tipo: descripción`.
Usa un tipo en minúsculas y un verbo en imperativo, como en
`docs: explain benchmark commands`. Revisa los títulos antes de publicar una rama.
