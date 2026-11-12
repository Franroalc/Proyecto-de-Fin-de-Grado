# 06. Interfaz React y manual de uso

[Índice](README.md) · [Pruebas](07_pruebas_y_evaluacion.md)

Fuentes: [main.jsx](../../app/frontend/src/main.jsx), [api.js](../../app/frontend/src/api.js) y [styles.css](../../app/frontend/src/styles.css). Esta descripción se basa en la inspección del código; no sustituye una validación visual o de usabilidad con usuarios.

## 1. Organización de la interfaz

La aplicación presenta navegación lateral, cabecera, un botón de generación y tres indicadores: tamaño de la plantilla, número de plazas solicitadas y horizonte. Las cinco secciones se seleccionan mediante botones; no cambian la URL ni representan rutas independientes.

| Sección | Operaciones disponibles | Alcance de edición |
| --- | --- | --- |
| Cuadrante | Consultar calendario, diagnóstico, costes, evolución y exportar resultado | No permite arrastrar ni cambiar asignaciones finales |
| Plantilla | Añadir o eliminar profesionales; editar nombre y contrato | Ausencias, competencias y preferencias se modifican en JSON |
| Coberturas | Cambiar fechas del horizonte, plazas y marca de festivo | Nuevos turnos, horarios y competencias requeridas se modifican en JSON |
| Configuración | Editar políticas visibles y parámetros del algoritmo | Los campos de políticas se generan a partir de las claves presentes |
| Datos JSON | Importar/exportar problema, editar borrador, validar, aplicar, descartar y cargar ejemplo | Permite editar también historial y campos sin formulario |

Cambiar el horizonte no desplaza automáticamente las fechas de los turnos. Eliminar una persona no limpia las referencias del historial. Estos casos pueden requerir editar el JSON antes de que el backend vuelva a admitir la instancia.

## 2. Estado de la aplicación

`App` mantiene los siguientes valores con `useState`:

| Estado | Responsabilidad |
| --- | --- |
| `data` | Problema aplicado y configuración del algoritmo |
| `tab` | Sección seleccionada |
| `result` | Última propuesta calculada o `null` |
| `error` | Mensaje de error visible |
| `notice` | Aviso informativo |
| `busy` | Validación o generación en curso |
| `loading` | Carga del ejemplo en curso |
| `draft` | Texto del editor JSON del problema |

La carga inicial ejecuta `load()` desde `useEffect`, consulta `/api/ejemplo` y prepara tanto `data` como `draft`. Si falla, se muestra un error y una acción para reintentar.

`update(next)` sustituye los datos, regenera el borrador y borra el resultado. Esto evita mostrar como vigente una propuesta calculada para otra entrada o configuración. La edición del área JSON solo modifica `draft` hasta validar y aplicar.

`dirty` compara el texto del borrador con `JSON.stringify(problema, null, 2)`. Es una comparación textual: cambiar únicamente espacios también marca el borrador como pendiente. Mientras exista esa diferencia, el botón de generar permanece deshabilitado.

```mermaid
stateDiagram-v2
    [*] --> Cargando
    Cargando --> Preparado: ejemplo recibido
    Cargando --> ErrorCarga: error de conexión
    ErrorCarga --> Cargando: reintentar
    Preparado --> Borrador: editar texto JSON
    Borrador --> Preparado: validar y aplicar o descartar
    Preparado --> Calculando: generar
    Calculando --> ConResultado: respuesta correcta
    Calculando --> Preparado: error mostrado
    ConResultado --> Preparado: editar datos o configuración
    ConResultado --> Calculando: generar de nuevo
```

El diagrama resume el flujo de trabajo, no una máquina de estados implementada como tal: el código usa estados independientes.

## 3. Formulario numérico y validación

`NumberField` transforma un valor vacío en `null` y el resto mediante `Number`. Utiliza `step="any"` por defecto. La fracción de jornada y los límites opcionales comparten este componente, aunque sus condiciones semánticas sean diferentes.

Vaciar un máximo contractual es válido porque desactiva ese límite. Vaciar una probabilidad o un descanso no lo es: el backend rechazará `null`. Los controles visuales tampoco garantizan enteros para población, rachas o generaciones. La validación Python es la autoridad final sobre los valores admitidos.

Al añadir un profesional se genera un ID con `crypto.randomUUID()`, contrato de jornada completa y listas vacías. La persona nueva no tiene competencias: si los turnos las requieren, no podrá cubrirlos hasta incorporarlas en JSON.

## 4. Comunicación y errores

`api(path, data)` usa `fetch` con URLs relativas `/api/...`. Cuando no se pasa `data` realiza GET; cuando se pasa, realiza POST con JSON. Se distinguen fallos de conexión, respuestas no interpretables como JSON y estados HTTP no satisfactorios.

`run()` marca ocupación, borra errores y resultados anteriores y solicita planificación. Si termina correctamente, guarda la respuesta y selecciona Cuadrante. El bloque `finally` restablece `busy`. `apply()` analiza el texto local, llama a validación HTTP y solo entonces sustituye el problema aplicado.

El contenido editable está dentro de un `fieldset` deshabilitado durante operaciones. La navegación permanece fuera y puede usarse para cambiar de sección. No hay `AbortController`, cancelación, consulta de estado ni reintento automático. Cerrar la página no cancela el cálculo en el servidor.

## 5. Representación del resultado

La tabla muestra una fila por persona y una columna por fecha. Las fechas se obtienen de la primera entrada del calendario; una plantilla vacía deja la lista de columnas vacía. Cada tipo se representa con una etiqueta de texto y color. La leyenda incluye M, T, N, S, D, G12 y G24.

La fecha se transforma en el navegador añadiendo `T12:00:00` antes de formatearla con configuración española. El resultado se muestra como día de la semana, día y mes. Los estados S/D conservan la semántica del backend; no calculan derechos a descanso en el navegador.

El diagnóstico imprime código, detalle e ID de profesional cuando existe. Aunque el JSON contiene `turno_id`, la lista visible no lo imprime explícitamente. Para localizar ciertas vacantes con precisión puede ser necesario consultar el archivo exportado. El calendario por personas no contiene una fila específica de plazas sin cubrir.

La evolución se presenta en una tabla desplegable con generación, incumplimientos y coste. No hay gráfico ni actualización durante la búsqueda. Los costes se redondean a dos decimales en pantalla; el JSON conserva el valor numérico exportado.

## 6. Importación y exportación

El archivo importado se lee con `file.text()` y sigue el mismo recorrido que «Validar y aplicar». Debe contener el problema directamente, sin el envoltorio HTTP. La configuración genética actual se conserva y también se valida en esa petición.

`download` crea un `Blob` de JSON, obtiene una URL temporal, activa un enlace de descarga y revoca la URL después. No envía el archivo a un servicio de almacenamiento. «Exportar entrada» guarda `planificacion.json` con el problema aplicado, sin configuración genética. «Exportar resultado» guarda `cuadrante.json`, que sí incluye la configuración utilizada.

Si hay un borrador sin aplicar, la exportación de entrada recoge el problema aplicado, no ese borrador. Antes de conservar cambios del editor, hay que validarlos y aplicarlos. Recargar o volver a cargar el ejemplo sustituye el estado de la sesión.

## 7. Recorrido de usuario

1. Arrancar la aplicación según [Instalación](08_instalacion_y_mantenimiento.md) y cargar el ejemplo ficticio.
2. Revisar Plantilla: nombres, fracciones y máximos efectivos. Añadir competencias y ausencias desde JSON cuando proceda.
3. Revisar Coberturas: fechas, horarios ya existentes, número de plazas y turnos marcados como festivos. Modificar el JSON para crear otros turnos.
4. Revisar Configuración: descansos, rachas, pesos, población, generaciones y semilla. La ausencia de una clave de política en JSON hace que se aplique su valor por defecto en el backend, aunque no aparezca un campo en esta pantalla.
5. Si se ha editado JSON, pulsar «Validar y aplicar». Corregir errores hasta que los datos queden aplicados.
6. Generar el cuadrante y esperar a que finalice. Revisar la factibilidad antes de interpretar los costes blandos.
7. Examinar incumplimientos, distribución por personas y evolución. Si el resultado está incompleto, conservar también su diagnóstico.
8. Exportar entrada y resultado para conservar la ejecución antes de cerrar o cambiar los datos.

## 8. Diseño visual y accesibilidad implementada

CSS define una navegación lateral, paneles, tarjetas e indicadores de turno. Las tablas permiten desplazamiento horizontal. Hay adaptaciones a anchuras de 1000 y 650 píxeles; en pantallas pequeñas la navegación pasa a una franja superior.

El código incluye etiquetas de formulario, `aria-label` para navegación, coberturas y festivos, `role="alert"` para errores, una región `aria-live="polite"` para avisos y estilos de foco visible. Las letras de turno acompañan al color. Son medidas presentes en el código, no una certificación de accesibilidad: falta revisar contraste, navegación completa con teclado y uso con lector de pantalla.

## 9. Evolución de la interfaz

Las mejoras más directamente relacionadas con el estado actual serían extraer componentes de formularios y resultado, añadir edición guiada de los datos hoy delegados a JSON, mostrar el identificador de turno en el diagnóstico y permitir guardar escenarios. Para trabajos largos, un protocolo asíncrono permitiría progreso y cancelación. Estas posibilidades están pendientes y no deben mostrarse como funcionalidades ya disponibles.
