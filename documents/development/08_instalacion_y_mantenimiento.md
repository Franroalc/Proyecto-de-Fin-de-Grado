# 08. Instalación, operación y mantenimiento

[Índice](README.md) · [Guía para la memoria](09_guia_para_la_memoria.md)

## 1. Requisitos del proyecto

El backend declara Python >= 3.11. Para ejecutarlo desde el repositorio no necesita dependencias externas de ejecución ni instalar un paquete web. Para construir o desarrollar el frontend se necesita Node.js con npm y las dependencias declaradas en [package.json](../../app/frontend/package.json).

La comprobación documentada utilizó Python 3.14.7, Node 24.21.0, npm 11.19.0 y Vite 6.4.3 instalado localmente. Son versiones observadas, no mínimos universales ni una garantía de compatibilidad con cualquier versión posterior. Los rangos de `package.json` permiten variación entre instalaciones.

Los ejemplos siguientes parten de la raíz del repositorio, la carpeta que contiene `app`, `examples`, `tests` y `pyproject.toml`.

## 2. Ejecutar únicamente el optimizador

```powershell
python --version
python -m app.backend --semilla 42
```

La salida predeterminada es `output/cuadrante.json`. No hace falta compilar React para este recorrido. Para conocer todos los argumentos:

```powershell
python -m app.backend --help
```

Un entorno virtual puede aislar futuras dependencias aunque actualmente el núcleo no necesite paquetes externos:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m app.backend --semilla 42
```

Invocar directamente ese ejecutable evita depender de la activación del entorno en PowerShell.

## 3. Aplicación web compilada

Desde la raíz:

```powershell
Set-Location app/frontend
npm install
npm run build
Set-Location ../..
python -m app.backend.server
```

Abrir `http://127.0.0.1:8000`. El servidor Python atiende tanto `/api` como los recursos de `app/frontend/dist`. Después de modificar JSX, CSS o `api.js`, hay que volver a compilar para actualizar esta modalidad.

El servidor escucha explícitamente en `127.0.0.1`. Se puede elegir puerto:

```powershell
python -m app.backend.server --port 8001
```

En ese caso la aplicación compilada se abre en el nuevo puerto y sus peticiones relativas siguen usando el mismo origen. El servidor no ofrece un argumento para escuchar en otra dirección.

## 4. Desarrollo con Vite

Terminal del backend, desde la raíz:

```powershell
python -m app.backend.server
```

Otra terminal, desde la raíz:

```powershell
Set-Location app/frontend
npm install
npm run dev
```

Abrir la dirección que imprima Vite. Su proxy redirige `/api` a `http://127.0.0.1:8000`. Si se cambia el puerto del backend hay que ajustar [vite.config.js](../../app/frontend/vite.config.js). `npm run preview` permite previsualizar una compilación existente y también tiene proxy configurado; no inicia el backend.

`npm install` requiere acceso al registro cuando faltan dependencias. Para reproducir una entrega conviene conservar un archivo de bloqueo de dependencias junto con el código y utilizar el flujo de instalación correspondiente; esta recomendación no sustituye el registro de las versiones efectivamente usadas.

## 5. Ejecutar verificaciones

Desde la raíz:

```powershell
python -m unittest discover -s tests -v
```

Para comprobar la compilación, desde `app/frontend`:

```powershell
npm run build
```

Las pruebas necesitan crear archivos temporales y abrir un puerto local efímero. La compilación necesita lanzar esbuild como subproceso. Si un entorno restringido bloquea estas operaciones, su fallo debe distinguirse de un defecto del programa, tal como se registra en [Pruebas y evaluación](07_pruebas_y_evaluacion.md).

Para comprobar la interfaz en Chromium, seguir los pasos de [validación de la interfaz](10_validacion_interfaz.md).

## 6. Diagnóstico de problemas

| Síntoma | Comprobación | Acción |
| --- | --- | --- |
| No se encuentra `app` | Directorio actual y ejecutable Python | Ejecutar desde la raíz o configurar la instalación del paquete |
| Página con «Recurso no encontrado» | Existencia de `app/frontend/dist/index.html` | Compilar el frontend |
| Vite se abre pero falla la API | Backend activo y destino del proxy | Arrancar Python en el puerto esperado |
| Puerto ocupado | Mensaje al iniciar el servidor | Elegir otro puerto y ajustar proxy si se utiliza Vite |
| Error 400 | Mensaje `error` y tipos de campos | Corregir entrada o parámetros |
| Error 409 | Otra búsqueda en curso | Esperar a que termine antes de reintentar |
| Tiempo agotado | La búsqueda alcanzó el límite configurado | Revisar el tiempo máximo y el presupuesto de búsqueda antes de reintentar |
| Generación deshabilitada | Borrador JSON pendiente, carga u operación activa | Aplicar o descartar el borrador, o esperar a que termine o se cancele el trabajo |
| Resultado desaparece al editar | Cambio de datos o configuración | Comportamiento previsto; generar una nueva propuesta |
| El resultado es no factible | Diagnóstico, historial y recursos de la instancia | Revisar datos y presupuesto de búsqueda; no asumir imposibilidad |
| «Exportar entrada» no contiene el borrador | Ediciones sin aplicar | Validar y aplicar antes de exportar |
| Las modificaciones se pierden al recargar | Estado únicamente en memoria | Exportar e importar archivos para conservar escenarios |

## 7. Conservación y trazabilidad

Guardar por ejecución un directorio con problema, resultado, revisión de código, entorno y notas sobre propósito. Utilizar un nombre de salida distinto cuando se quiera comparar semillas, porque `guardar_resultado` sobrescribe archivos existentes.

El directorio `output` está excluido por [.gitignore](../../.gitignore). Esto evita versionar todas las ejecuciones, pero obliga a copiar explícitamente a documentación los resultados seleccionados como evidencia. La colección actual incluye una copia del resultado de referencia con su manifiesto.

La salida no sustituye a la entrada: no contiene todos los datos necesarios para reconstruir el problema. La exportación de entrada de la interfaz tampoco contiene la configuración genética; conservar el resultado permite recuperar esos parámetros.

## 8. Incorporar una restricción nueva

1. Definir qué regla se pretende representar y si es dura o blanda. Especificar fechas, períodos, historial y casos frontera antes del código.
2. Añadir el dato al modelo y validar su dominio. Determinar si el adaptador JSON lo admite por los campos de la dataclass o necesita una conversión explícita.
3. Implementar el cálculo en el evaluador con un código de incumplimiento estable o un término de coste documentado.
4. Revisar cómo afecta a la reparación. El criterio de aceptar únicamente una reducción del recuento duro puede no funcionar con obligaciones que requieren varias asignaciones simultáneas.
5. Añadir pruebas con resultados esperados independientes: frontera exacta, infracción, historial y combinación con reglas existentes.
6. Actualizar instancia de ejemplo, formularios o editor JSON, contrato y trazabilidad documental.

Los formularios de políticas se construyen desde las claves presentes en el problema cargado. Añadir un campo con valor por defecto al backend no garantiza que aparezca al editar una instancia antigua que lo omite.

## 9. Incorporar un operador nuevo

Mantener cromosomas de longitud fija, IDs válidos, generador `Random` recibido y progenitores intactos. Definir si el operador produce uno o varios descendientes y cómo se integra en el tamaño poblacional. Revisar casos de cero/un gen y los efectos sobre reproducibilidad.

Una mejora local después de reparar podría reducir coste blando, pero necesita una comparación con el algoritmo actual bajo presupuesto comparable. La mera introducción de otro operador no permite afirmar mejor rendimiento.

## 10. Prioridades de evolución

| Prioridad de trabajo propuesta | Cambio | Criterio de evaluación |
| --- | --- | --- |
| Validación del dominio | Acordar políticas e historial con el centro | Casos revisados por responsables y reglas trazables |
| Evidencia experimental | Más instancias, semillas y comparación con inicialización | Calidad, variabilidad y tiempo registrados |
| Rendimiento | Perfilado, índices y evaluación incremental | Igual evaluación en casos de referencia y reducción de tiempo medida |
| Persistencia | Guardar escenarios, revisiones y resultados | Recuperación reproducible y coherencia de referencias |
| Experiencia de uso | Formularios de ausencias, historial y preferencias | Recorridos completos verificados con usuarios |
| Ejecuciones largas | Cola, estado de trabajo y cancelación | Operación recuperable sin bloquear la interacción |

El alcance actual es local. Una eventual publicación en red requeriría diseñar autenticación, autorización, transporte, límites de recursos y tratamiento de datos, además de sustituir o integrar adecuadamente el servidor de desarrollo. Estas capacidades no forman parte de la implementación documentada.
