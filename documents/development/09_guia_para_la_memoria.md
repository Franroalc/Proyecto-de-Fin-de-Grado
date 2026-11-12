# 09. Guía para redactar la memoria del TFG

[Índice](README.md)

## 1. Cómo utilizar esta documentación

La colección proporciona material técnico contrastado con el repositorio. La memoria debe convertirlo en una argumentación: qué problema se aborda, qué decisiones se toman, cómo se implementan y qué evidencias permiten valorar el resultado. Evitar que el capítulo de desarrollo sea solo una lista de archivos o una transcripción completa del código.

Se propone dedicar el cuerpo de la memoria a conceptos, decisiones, figuras y resultados, dejando diccionarios JSON, comandos y listados extensos en anexos. La extensión definitiva debe ajustarse a las instrucciones del centro y del tutor; no se ha inferido aquí una norma de formato o número de páginas.

## 2. Correspondencia con la estructura LaTeX existente

| Capítulo o anexo | Material técnico de partida | Elaboración adicional necesaria |
| --- | --- | --- |
| C1. Introducción | [Alcance y requisitos](01_alcance_y_requisitos.md) | Motivación, objetivos personales, contexto y organización de la memoria |
| C2. Estado del arte | Distinción entre restricciones y objetivos del [modelo](03_modelo_y_restricciones.md) | Lectura crítica de bibliografía y comparación respaldada por citas |
| C3. Propuesta | Requisitos, casos de uso, alcance y [arquitectura](02_arquitectura_y_decisiones.md) | Objetivos evaluables y justificación del alcance acordado |
| C4. Diseño | Diagramas, entidades, semántica temporal, fórmulas y contratos | Seleccionar las figuras y decisiones más relevantes |
| C5. Desarrollo | [Algoritmo](04_algoritmo_genetico.md), [API](05_datos_api_y_cli.md) e [interfaz](06_interfaz_y_manual.md) | Explicar integración y dificultades reales con evidencia de desarrollo |
| C6. Pruebas | [Pruebas y evaluación](07_pruebas_y_evaluacion.md) | Ampliar experimentos y validar interacción de usuario |
| C7. Conclusiones | Resultados observados, límites y [mantenimiento](08_instalacion_y_mantenimiento.md) | Valorar cada objetivo y formular conclusiones propias |
| A1. Manual | Instalación y recorrido de usuario | Capturas reales y procedimiento final de entrega |
| A2. Detalles técnicos | Contratos JSON, API, inventario de pruebas y evidencias | Elegir información útil para reproducir el trabajo |

## 3. Textos de partida adaptables

Los siguientes párrafos pueden servir de borrador técnico. Deben integrarse con las referencias y la narrativa de la memoria, y actualizarse si cambia el código.

### Descripción de la solución

Se ha desarrollado un prototipo local de planificación de turnos de enfermería que separa la definición del problema de su resolución. La entrada describe la plantilla, las coberturas, los contratos y las reglas aplicables al horizonte. El núcleo Python evalúa propuestas y ejecuta una búsqueda genética, mientras que la interfaz React permite editar los datos, solicitar una planificación y consultar el calendario junto con su diagnóstico. Esta separación permite ejecutar el mismo optimizador desde línea de comandos y desde una API HTTP local.

### Decisión de representación

Cada individuo representa una asignación de profesionales a plazas de cobertura. La longitud del cromosoma es la suma de las plazas solicitadas y cada gen contiene un identificador estable o una vacante. Así, la demanda queda incorporada a la representación y las carencias de cobertura se conservan explícitamente. Los estados de saliente y descanso se derivan de los intervalos asignados, evitando tratarlos como turnos que requieran cobertura adicional.

### Función de evaluación

La comparación de soluciones utiliza una pareja formada por el número de incumplimientos duros y un coste blando agregado. La ordenación lexicográfica prioriza siempre la reducción de incumplimientos; entre propuestas con el mismo valor duro se favorece el menor coste de preferencias y dispersión de carga. La carga se normaliza por la fracción de jornada para comparar contratos de distinta dedicación. El resultado conserva el desglose de penalizaciones y los conflictos detectados, de modo que la valoración puede inspeccionarse junto al calendario.

### Reparación y límite de la búsqueda

Tras los operadores genéticos se reconstruye el descendiente en un orden aleatorio de plazas. Se priorizan las asignaciones heredadas y, a continuación, una menor carga relativa. Una asignación solo se acepta si reduce el recuento de incumplimientos duros. Este procedimiento permite obtener propuestas compatibles o parciales sin forzar conflictos para cubrir la demanda. Al tratarse de una construcción sin retroceso y una búsqueda con presupuesto finito, no se garantiza encontrar toda solución factible ni alcanzar un óptimo global.

### Resultado comprobado

En la revisión del 20 de septiembre de 2026 se ejecutaron satisfactoriamente las 33 pruebas existentes de dominio, algoritmo, CLI y API HTTP, y se compiló el frontend. La instancia ficticia semanal, ejecutada con semilla 42 y la configuración predeterminada de la CLI, produjo una propuesta con cero incumplimientos duros y coste blando 2,6875. Su coste inicial era 3,4375 y la evolución terminó en la generación 24. Estos resultados verifican el funcionamiento del caso observado, pero no constituyen un estudio estadístico ni una validación con datos asistenciales reales.

## 4. Figuras y tablas que merece la pena incorporar

| Elemento | Fuente | Qué debe explicar su pie |
| --- | --- | --- |
| Diagrama de arquitectura | Capítulo 02 | Independencia del núcleo y canales de uso |
| Secuencia de planificación | Capítulo 02 | Validación, bloqueo, cálculo y respuesta síncrona |
| Diagrama de entidades | Capítulo 03 | Relaciones entre profesionales, turnos e historial |
| Ejemplo de una noche entre dos fechas | Capítulo 03 | Diferencia entre comienzo, horas diarias y saliente |
| Pseudocódigo de reparación y evolución | Capítulo 04 | Orden de operadores y condiciones de aceptación/parada |
| Captura del cuadrante | Captura futura del navegador | Datos usados, estado y alcance de lo visible |
| Tabla de trazabilidad | Capítulos 01 y 07 | Relación entre requisitos, código y pruebas |
| Curva de coste por generación | JSON de evidencia | Semilla, configuración y factibilidad de esa ejecución |

Los diagramas Mermaid ya describen el diseño, pero no se insertan directamente como figuras LaTeX. Exportarlos y verificar que los textos sean legibles a la escala final. Cualquier gráfico experimental debe indicar unidades, configuración y origen de sus datos. Una captura decorativa no sustituye una evidencia de funcionamiento.

## 5. Estado de la plantilla y ajustes de integración

La inspección de [main.tex](../memory/main.tex) detecta referencias a `capitulos/`, mientras los archivos están en `chapters/`. Su `graphicspath` apunta a `imagenes/`, mientras los recursos están en `images/`. Antes de compilar una memoria actualizada habrá que alinear esas rutas.

[referencias.tex](../memory/chapters/referencias.tex) utiliza `bibliography{bibliografia}`, y el archivo real está en `chapters/bibliografia.bib`. La ruta de bibliografía deberá revisarse según se compile desde el documento principal o como subarchivo. La plantilla incluye `nocite{*}`, que incorpora todas las entradas de la bibliografía aunque no se citen en el cuerpo.

Los capítulos C3 a C7 contienen texto de marcador. C1 incluye ejemplos de uso de LaTeX y la bibliografía contiene referencias de muestra ajenas al desarrollo del planificador. La portada, los resúmenes y las palabras clave también requieren completar datos. El PDF que ya existe no se ha regenerado en esta revisión y no debe considerarse una exportación de la nueva documentación.

Al ampliar las ecuaciones o añadir entornos de alineación puede resultar necesario incorporar `amsmath` al preámbulo. Los identificadores con guion bajo deben escribirse con un mecanismo de código literal o escaparse correctamente. Revisar también acentos y Unicode en listados según la configuración de `listings`.

Estas observaciones se documentan para la siguiente fase de redacción. Los archivos LaTeX originales se han conservado; no se atribuye a esta revisión una compilación de la memoria.

## 6. Bibliografía y afirmaciones que necesitan fuentes externas

Esta documentación describe el código local; no incorpora una nueva revisión de literatura ni una revisión jurídica. El registro [requisitos_y_decisiones.md](requisitos_y_decisiones.md) conserva referencias consultadas en una fase previa, pero sus resúmenes no sustituyen la lectura y cita de las fuentes originales.

Para el estado del arte, revisar los artículos de `documents/references`, comprobar autores, título, año, publicación y DOI o URL, y sintetizar qué problema y restricciones resuelve cada propuesta. Comparar representación, método, datos y criterios de evaluación. No atribuir resultados a un documento solo por su nombre de archivo.

Las afirmaciones generales sobre complejidad del problema de planificación y propiedades de metaheurísticas necesitan bibliografía apropiada. La expresión `(n + 1)^L` de esta documentación caracteriza el espacio de la representación actual; no sustituye una demostración formal de complejidad del problema.

Para cualquier afirmación normativa hay que determinar colectivo, centro, período de vigencia y fuente aplicable. Los manuales históricos del repositorio y los valores de demostración no bastan para afirmar que el sistema cumple toda la normativa vigente del SAS.

## 7. Formulaciones precisas para la defensa

| Formulación que requiere más evidencia | Formulación respaldada por la implementación actual |
| --- | --- |
| «El algoritmo obtiene el cuadrante óptimo» | «Devuelve la mejor propuesta encontrada en su ejecución» |
| «Si falla, el problema es imposible» | «No se ha encontrado una solución factible con esa ejecución» |
| «Cumple toda la normativa del SAS» | «Comprueba las restricciones implementadas y configuradas sobre los datos aportados» |
| «La equidad queda garantizada» | «Se penaliza la dispersión de horas, noches y festivos normalizada por jornada» |
| «Las pruebas cubren el 100 %» | «Se han ejecutado 33 métodos de prueba; no se ha medido cobertura de código» |
| «Se ha validado la usabilidad» | «Se ha implementado la interfaz y verificado su compilación; falta evaluación con usuarios» |
| «Funciona en tiempo real para un hospital» | «La instancia semanal observada tardó aproximadamente 5,74 segundos en este entorno» |
| «Hay gestión de base de datos» | «Se utilizan archivos JSON y estado temporal en el navegador» |

## 8. Preguntas técnicas para preparar

**¿Por qué se compara primero la factibilidad?** Porque ninguna mejora de preferencias debe compensar una infracción dura en el modelo. La pareja lexicográfica expresa esa prioridad sin elegir una constante de penalización arbitrariamente grande.

**¿Por qué normalizar por jornada?** Para comparar carga relativa: una persona a media jornada no debería recibir, por el objetivo de equidad, las mismas horas absolutas que una a tiempo completo. Esto no sustituye sus máximos contractuales ni modela por sí solo todas las diferencias de disponibilidad.

**¿Por qué incluir historial?** Porque descansos, rachas y acumulaciones no empiezan de cero el primer día del horizonte. El historial es fijo y debe cubrir la información relevante para cada regla.

**¿Qué aporta el algoritmo después de reparar?** Los operadores y la selección exploran distintas distribuciones y conservan mejores propuestas. La reparación guía la factibilidad, mientras la evaluación blanda permite preferir ciertas soluciones completas. La magnitud de esa aportación requiere compararla contra la inicialización.

**¿Cuál es el principal cuello de botella previsible?** La reevaluación completa por cada candidato durante reparación. Esta conclusión procede de los bucles del código; su importancia relativa debe confirmarse con perfilado antes de optimizar.

## 9. Lista de preparación de la entrega

- Confirmar el alcance final con el tutor y actualizar los objetivos conforme a lo implementado.
- Guardar una revisión identificable del código, documentación y evidencias utilizadas.
- Completar el estado del arte y sustituir la bibliografía de muestra por fuentes realmente consultadas.
- Realizar los experimentos adicionales que se vayan a discutir, conservando también ejecuciones no factibles.
- Revisar manualmente la aplicación y obtener capturas reales con datos ficticios identificados.
- Incorporar las secciones seleccionadas en LaTeX, corregir rutas y completar portada y resúmenes.
- Compilar el documento final y comprobar figuras, tablas, referencias, fórmulas y anexos.
- Redactar conclusiones que distingan objetivos alcanzados, límites del estudio y trabajo futuro.
