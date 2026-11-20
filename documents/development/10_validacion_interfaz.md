# Prueba de uso de Turnia

El 20 de noviembre de 2026 se superaron cuatro pruebas automáticas en Chromium (10,9 s). Cubren edición guiada y validación, ayuda del tiempo máximo, descarga de JSON y PDF de un bloque, y recuperación tras introducir una entrada inválida. Las sesiones con participantes siguen pendientes.

## Preparación

Desde app/frontend ejecutar `npm ci`, `npx playwright install chromium --only-shell`, `npm run build` y `npm run test:e2e` para repetir la comprobación automática. Playwright inicia el servidor de pruebas en el puerto 18765.

Para la sesión moderada, arrancar `python -m app.backend.server` desde la raíz y abrir http://127.0.0.1:8000 en una ventana nueva. Preparar el archivo examples/urgencias_semana.json y una copia con la lista enfermeros vacía. Usar datos ficticios. Invitar a personas que elaboren o revisen cuadrantes y registrar su experiencia por separado. Pedir permiso para tomar notas anónimas. Asignar un código de sesión y dedicar unos 15 minutos por persona.

## Tareas que se leen al participante

1. Ha cambiado el nombre del primer profesional a «Profesional de prueba». Actualiza la plantilla, prepara la propuesta semanal y enséñame dónde aparece el cambio.
2. Conserva el cuadrante en un formato que puedas imprimir y en otro que permita analizar las asignaciones. Localiza los dos archivos descargados.
3. Importa el archivo de plantilla vacía y genera una propuesta. Explica si se han cubierto los turnos y enséñame dónde lo has comprobado.
4. Recupera los datos del ejemplo y comprueba que puedes volver a generar una propuesta factible.

## Ficha del observador

Iniciar el cronómetro al leer cada tarea y detenerlo al alcanzar el objetivo o cuando la persona decida abandonarla. Anotar por separado la espera de cálculo. Permitir que la persona explore antes de ofrecer ayuda. Copiar la tabla para cada sesión y anotar fecha, navegador, versión del proyecto y experiencia con cuadrantes.

| Tarea | Criterio observable | Resultado (autónomo, con ayuda, incompleto) | Tiempo y espera | Error, ayuda o comentario literal |
| --- | --- | --- | --- | --- |
| 1 | El nuevo nombre aparece en el calendario generado | | | |
| 2 | Localiza el PDF y el JSON del resultado | | | |
| 3 | Identifica la falta de cobertura mediante el diagnóstico | | | |
| 4 | Vuelve a obtener una propuesta factible | | | |

Al terminar, preguntar qué tarea costó más y qué información echó en falta para decidir si usaría el cuadrante. Para cada tarea, resumir cuántas personas la completaron sin ayuda sobre el total observado, la mediana de tiempo y los errores repetidos. Vincular cada mejora a una observación concreta y repetir la tarea afectada tras corregirla.
