# 06. Interfaz React y manual de uso

## Preparar los datos

| Sección | Operación |
| --- | --- |
| Plantilla | Editar nombres, jornadas y límites. Añadir competencias, ausencias y preferencias. Para eliminar una persona con historial, retirar antes sus asignaciones. |
| Coberturas | Cambiar el horizonte y gestionar turnos, horas, plazas, competencias y festivos. El cambio de horizonte conserva las fechas de los turnos existentes. |
| Historial | Gestionar asignaciones previas vinculadas a profesionales de la plantilla. |
| Configuración | Ajustar políticas del centro, parámetros del algoritmo y tiempo máximo de búsqueda. |
| Datos JSON | Importar y exportar la instancia, editar el borrador, validar y aplicar, descartar cambios o cargar el ejemplo. |

Los campos numéricos tienen ayudas contextuales. Tras editar el JSON, usar «Validar y aplicar» o «Descartar cambios JSON» antes de generar. Editar los datos aplicados o la configuración genética retira el cuadrante anterior.

## Generar y revisar

1. Seleccionar «Generar cuadrante». La interfaz bloquea la edición y consulta el trabajo cada 500 ms. Antes de la primera generación indica que se está preparando la población.
2. Consultar la generación y los incumplimientos del mejor individuo. Para detener la búsqueda, usar «Cancelar planificación». La cancelación y el vencimiento del plazo terminan sin cuadrante parcial.
3. Revisar la factibilidad, el diagnóstico, el desglose de costes y la evolución. La vista usa una fila por profesional y una columna por fecha. Cada bloque contiene hasta siete días a partir de la fecha inicial, con un selector cuando hay más de un bloque.
4. Consultar el identificador de turno en el JSON del resultado cuando sea necesario localizar una incidencia. Los costes visibles se redondean a dos decimales.

## Guardar y recuperar

- «Exportar entrada» descarga `planificacion.json` con el problema aplicado.
- «Exportar JSON», en Cuadrante, descarga `cuadrante.json` con asignaciones, evaluación, configuración y evolución.
- La descarga del calendario genera en el navegador un PDF para un bloque o un ZIP con un PDF por bloque. Cambiar la semana visible no afecta al contenido del ZIP.
- «Importar JSON» admite una entrada y también el formato legado `turnia.escenario` versión 1. El formato legado restaura el problema, la configuración y el límite de tiempo. Si incluye ejecución, la API reconstruye el cuadrante sin volver a buscar. La exportación de entrada actual genera un JSON de problema.

El navegador conserva temporalmente los cambios. Las descargas se generan localmente y permiten guardar los archivos fuera de la sesión.

## Componentes

`main.jsx` coordina los datos aplicados, el borrador, el trabajo activo y el resultado. `formularios.jsx` agrupa la edición de disponibilidad y `Turnos.jsx` gestiona coberturas e historial. `CampoConAyuda.jsx` aporta etiquetas y ayuda contextual. `calendarWeeks.js` calcula los bloques y `calendarPdf.js` genera los PDF y el ZIP mediante jsPDF y fflate. `escenarios.js` valida la envoltura del formato legado antes de enviar la ejecución al servidor.
