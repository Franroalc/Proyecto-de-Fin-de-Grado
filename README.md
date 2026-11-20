# Planificación de enfermería de urgencias del SAS

Modelo de dominio, evaluación de restricciones, algoritmo genético, API local e
interfaz React. Python 3.11 o superior para el backend, sin dependencias externas.
El frontend requiere Node.js y npm para compilar.

## Convención de commits

Todos los commits del proyecto deben llevar un título en inglés con el formato
`tipo: descripción`. Escribe el tipo en minúsculas y empieza la descripción
con un verbo en imperativo, como en `feat: export weekly shift calendars as PDF`.
Usa un tipo acorde con el cambio, por ejemplo `feat` para funcionalidades,
`fix` para correcciones, `test` para pruebas y `docs` para documentación.
Antes de publicar una rama, revisa sus commits y corrige los títulos que
incumplan esta convención.

## Documentación para la memoria del TFG

La [guía técnica de implementación](documents/development/README.md) desarrolla
el alcance y los requisitos, la arquitectura, el modelo temporal, las restricciones,
la formulación matemática, los operadores genéticos y la reparación, los contratos
JSON/HTTP, la interfaz y los procedimientos de instalación y mantenimiento.

Incluye diagramas, referencias al código, trazabilidad de las pruebas de Python y Chromium,
una ejecución de referencia conservada como evidencia y un protocolo de evaluación
experimental. La [guía de redacción](documents/development/09_guia_para_la_memoria.md)
relaciona estos documentos con los capítulos de la plantilla LaTeX y señala los
aspectos pendientes de completar para la memoria.

## Aplicación web

```powershell
cd app/frontend
npm install
npm run build
cd ../..
python -m app.backend.server
```

Abrir http://127.0.0.1:8000. Permite editar datos, generar cuadrantes y exportar
resultados. Para desarrollo con Vite y detalles del contrato HTTP, consultar
[app/frontend/README.md](app/frontend/README.md).

Turnia permite editar plantilla, competencias, disponibilidad, coberturas e historial mediante formularios o JSON. La búsqueda muestra el progreso y admite cancelación y tiempo máximo. El cuadrante se consulta por bloques de hasta siete días y se descarga como PDF o como ZIP con todos los PDF semanales. La entrada y el resultado también se exportan en JSON.

Los [experimentos reproducibles](experimentos/README.md) incluyen comparaciones semanales y mediciones de escala de 7, 30 y 365 días.

## Ejecutar

Desde PowerShell, en la raíz del proyecto:

```powershell
Set-Location 'F:\Proyectos\TFG\Proyecto-de-Fin-de-Grado'
python -m app.backend --semilla 42
python -m unittest discover -s tests -v
```

La primera orden lee `examples/urgencias_semana.json` y escribe
`output/cuadrante.json`. El ejemplo contiene datos ficticios: ocho enfermeros,
uno a media jornada, una ausencia por vacaciones, una preferencia de libranza
y 21 plazas M/T/N del 14 al 20 de septiembre de 2026.

Para otro horizonte y parámetros:

```powershell
python -m app.backend --entrada examples/urgencias_semana.json --salida output/cuadrante.json --poblacion 30 --generaciones 50 --elitismo 2 --torneo 3 --cruce 0.85 --mutacion 0.08 --paciencia 15 --semilla 42
```

Códigos de salida: `0` calendario factible, `1` no se encontró solución factible,
`2` entrada/configuración/archivo inválido. Los casos sin solución encontrada
también exportan su diagnóstico. No se afirma que sean matemáticamente imposibles.
La misma entrada, configuración y semilla reproducen el cromosoma y su evolución
en el mismo entorno; el tiempo de ejecución varía.

## Estructura

```text
app/
  backend/
    models.py             Entidades y validación
    fitness.py            Restricciones y evaluación explicable
    utils.py              Inicialización, torneo, cruce, mutación y reparación
    genetic_algorithm.py  Bucle evolutivo, elitismo y parada
    serialization.py      Entrada y salida JSON
    main.py               CLI
    __main__.py           Punto de entrada del paquete
    server.py             API HTTP y servidor local del frontend
  frontend/               Interfaz React con Vite
examples/
  urgencias_semana.json   Datos ficticios y política de demostración
tests/
  test_planificador.py    Pruebas unitarias y de integración
  test_api.py             Pruebas del contrato HTTP con servidor real
documents/
  development/           Documentación técnica extensa y guía para la memoria
    evidencias/           Resultado de referencia y manifiesto de verificación
  considerations/        Propuesta y enunciado originales
  memory/                Memoria original
  references/            Bibliografía y manuales originales
output/                   Resultados generados, excluidos de Git
pyproject.toml            Metadatos del paquete
```

Se adapta el prototipo existente de `app/backend` al dominio de enfermería.
La API anterior basada en `Medico` y días numéricos se sustituye por `Enfermero`,
fechas reales y `ProblemaPlanificacion`. Ejecutar como paquete con `python -m`.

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
no contabiliza ajustes de horario de verano. El evaluador y la reparación
priorizan claridad; falta medir y optimizar el rendimiento mensual/anual.
