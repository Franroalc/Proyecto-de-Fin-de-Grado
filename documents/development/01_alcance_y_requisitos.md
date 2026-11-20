# 01. Alcance, requisitos y trazabilidad

[Índice](README.md) · [Arquitectura](02_arquitectura_y_decisiones.md)

## 1. Problema que aborda el sistema

La planificación consiste en asignar profesionales a las plazas necesarias de cada turno de un horizonte temporal. Cada asignación debe ser compatible con la disponibilidad, las competencias, el contrato y el trabajo ya realizado por la persona. Entre las propuestas compatibles se busca mejorar el cumplimiento de preferencias y el reparto de horas, noches y festivos.

El producto actual es un prototipo local de apoyo a la planificación. El usuario introduce una instancia, configura la búsqueda y revisa un cuadrante acompañado de un diagnóstico. La decisión organizativa final queda fuera del algoritmo: no existe un proceso de aprobación, publicación a empleados o registro institucional.

La aplicación utiliza la marca visual «turnia». Su implementación está dividida en un backend Python y una interfaz React. El contexto del proyecto es enfermería de urgencias del SAS, pero las reglas del centro se aportan como parámetros. El código no contiene un catálogo normativo completo de un hospital.

## 2. Actores y responsabilidades

| Actor conceptual | Responsabilidad | Representación actual |
| --- | --- | --- |
| Persona que planifica | Introducir plantilla, demanda, límites e historial; generar y revisar propuestas | Usuario de la interfaz o CLI |
| Profesional de enfermería | Tener contrato, competencias, ausencias y preferencias | Entidad `Enfermero`; no tiene cuenta ni acceso propio |
| Responsable del centro | Validar que las políticas reflejan las necesidades reales | Actividad externa, sin flujo específico en la aplicación |
| Investigador o desarrollador | Reproducir ejecuciones, analizar resultados y ampliar reglas | API Python, JSON y pruebas |

No se implementan roles ni autenticación. Los actores son una herramienta de análisis de requisitos, no perfiles de acceso existentes.

## 3. Entradas, transformación y salidas

**Entradas:** fechas de inicio y fin, profesionales, contratos, ausencias autorizadas, preferencias, turnos con cobertura, competencias requeridas, reglas e historial fijo. La configuración del algoritmo se mantiene separada del problema para ejecutar distintas búsquedas sobre la misma instancia.

**Transformación:** validación estructural y de invariantes; expansión de turnos a plazas; generación de una población inicial; búsqueda por torneo, cruce, mutación, reparación y elitismo; evaluación del mejor individuo.

**Salidas:** estado de factibilidad, asignación por plaza, calendario por profesional y día, incumplimientos identificados, desglose del coste blando, parámetros usados, evolución por generación y duración de la búsqueda. El resultado puede contener plazas vacantes explícitas.

## 4. Requisitos funcionales

La numeración siguiente se introduce para facilitar la trazabilidad de la memoria; no implica que existiese una especificación numerada antes de desarrollar el prototipo.

| ID | Requisito | Implementación principal | Evidencia |
| --- | --- | --- | --- |
| RF-01 | Representar plantilla y contratos completos o parciales | `models.Enfermero`, `Contrato` | `test_limites_horas_y_turnos`, `test_equidad_proporcional_y_preferencias_no_superan_duras` |
| RF-02 | Expresar turnos M/T/N y guardias G12/G24 | `TipoTurno`, `Turno` | `test_guardias_y_tipos_invalidos` |
| RF-03 | Cubrir cada plaza con un profesional o señalar una vacante | `ProblemaPlanificacion.puestos`, `calcular_fitness` | `test_ids_reales_y_cobertura_multiple` |
| RF-04 | Impedir asignaciones durante ausencias y sin competencias | `Ausencia.afecta`, `calcular_fitness` | `test_ausencia_bloquea_noche_previa`, `test_competencias` |
| RF-05 | Detectar solapamientos y descansos insuficientes | `fitness.calcular_fitness` | Pruebas de descanso exacto, noche, guardia y solapamiento contenido |
| RF-06 | Aplicar límites horarios, de turnos y de rachas | `Contrato`, `Restricciones`, evaluador | Pruebas de límites, noches y días consecutivos |
| RF-07 | Incorporar trabajo anterior al horizonte | `AsignacionHistorica` y evaluador | Pruebas de historial y cruces de período |
| RF-08 | Favorecer preferencias y equidad proporcional | Desglose de restricciones blandas | Pruebas de preferencias, jornada parcial, noches y festivos |
| RF-09 | Generar propuestas mediante un algoritmo genético configurable | `algoritmo_genetico`, `utils` | Pruebas de operadores, reparación, reproducibilidad y elitismo |
| RF-10 | Explicar el resultado y exportarlo | `Evaluacion`, `resultado_a_dict`, CLI | `test_cli_exporta_y_codigos_de_salida`, `test_validate_and_plan` |
| RF-11 | Editar datos y visualizar calendario en navegador | `main.jsx`, `api.js` | Inspección del código; recorrido manual propuesto en el capítulo 07 |
| RF-12 | Importar y exportar la instancia JSON | `App.apply`, `download`, API de validación | Importación y descarga del resultado cubiertas en Chromium |
| RF-13 | Conservar resultados incompletos con diagnóstico | Estado `sin_solucion_factible_encontrada` | `test_instancia_imposible_se_reporta`, `test_infeasible_is_a_result` |

Código de referencia: [modelo](../../app/backend/models.py), [evaluador](../../app/backend/fitness.py), [optimizador](../../app/backend/genetic_algorithm.py), [frontend](../../app/frontend/src/main.jsx), [pruebas de dominio](../../tests/test_planificador.py) y [pruebas HTTP](../../tests/test_api.py).

La interfaz también permite fijar un plazo de 1 a 3600 segundos, usar formularios para disponibilidad, turnos e historial y descargar el calendario como PDF o ZIP de PDF semanales. El [manual de uso](06_interfaz_y_manual.md) recoge los recorridos y [el contrato de la API](05_datos_api_y_cli.md) describe los estados de ejecución.

## 5. Atributos de calidad

| Atributo | Mecanismo actual | Límite |
| --- | --- | --- |
| Explicabilidad | Incumplimientos con código y contexto; costes separados | No hay explicación contrafactual de por qué no se eligió otra persona |
| Reproducibilidad | Generador `Random` local y semilla exportada | Requiere mismos datos, orden, código y entorno; los tiempos cambian |
| Mantenibilidad | Dominio y algoritmo independientes de HTTP y React | El frontend concentra su lógica en un solo componente |
| Robustez de entrada | Validación en adaptadores y entidades | No equivale a un esquema JSON exhaustivo ni a validación normativa |
| Uso local | Backend sin dependencias externas de ejecución | Frontend requiere herramientas Node para compilar |
| Transparencia de fallos | Errores de entrada distintos de propuestas no factibles | La API no ofrece trabajos persistentes ni reintentos automáticos |
| Capacidad de respuesta | HTTP en varios hilos y límite de una búsqueda simultánea | La interfaz permite cancelar y fijar un plazo; el cálculo utiliza comprobaciones cooperativas |

## 6. Casos de uso principales

### CU-01. Preparar una instancia

El usuario carga el ejemplo o importa un JSON de problema. Revisa la plantilla, coberturas y reglas. Los datos avanzados se editan en la pestaña JSON y se envían a `/api/validar` antes de aplicarse. Una validación satisfactoria confirma que la entrada es admitida; no calcula un cuadrante ni demuestra que exista solución factible.

### CU-02. Generar y revisar un cuadrante

Con los datos aplicados y sin borrador pendiente, el usuario pulsa «Generar cuadrante». El cliente consulta el estado del trabajo, muestra el progreso y permite cancelarlo. Al terminar con resultado, muestra calendario por semanas, diagnóstico, costes y evolución. Si el optimizador está ocupado se devuelve HTTP 409.

### CU-03. Conservar una ejecución

El usuario exporta el problema y el resultado como dos archivos distintos. El resultado incluye la configuración genética y las restricciones, pero no copia todos los contratos, ausencias, preferencias ni el historial de entrada. Para reproducir una ejecución se necesitan ambos archivos y la versión del código. La interfaz no dispone de importación de resultados previos.

### CU-04. Investigar una propuesta incompleta

Si hay vacantes, el usuario revisa su diagnóstico, la disponibilidad y los límites. Puede comprobar que los datos representan correctamente la necesidad y repetir la búsqueda con otra semilla o presupuesto. El estado «sin solución factible encontrada» no demuestra imposibilidad matemática; tampoco justifica relajar una restricción real del centro.

## 7. Alcance excluido

No se implementan base de datos, autenticación, edición manual de asignaciones finales, publicación de cuadrantes, notificaciones, intercambio de turnos, integración con sistemas de personal ni auditoría persistente. La carpeta `app/database` contiene únicamente un marcador.

No se modelan el derecho a permisos, su saldo, el cómputo retribuido de ausencias, descansos compensatorios, reglas completas de fines de semana, descanso semanal por ventanas o cambios de hora. Las ausencias llegan autorizadas y se utilizan como indisponibilidad.

La instancia semanal incluida es ficticia. Todos sus turnos tienen `festivo: false`: sirve para ejecutar el flujo completo, pero no para medir el reparto de festivos. Los casos específicos de esa penalización se encuentran en las pruebas unitarias.

## 8. Condiciones para considerar útil una propuesta

La entrada debe describir el horizonte, contratos y demanda reales; las ausencias y competencias deben estar actualizadas; el historial debe cubrir las acumulaciones y descansos relevantes. Además, el perfil de restricciones necesita una validación externa por el centro. Estas condiciones explican por qué un resultado con cero incumplimientos es una conclusión sobre un modelo y sus datos, no una aprobación automática para su uso asistencial.
