# Interfaz React y API local

La documentación ampliada de implementación está en el
[capítulo de interfaz y manual](../../documents/development/06_interfaz_y_manual.md)
y en el [contrato de datos, API y CLI](../../documents/development/05_datos_api_y_cli.md).

Incluye plantilla, coberturas, políticas, configuración del algoritmo, edición e
importación JSON, calendario, diagnóstico, evolución y exportación de resultados.
Ausencias, preferencias, competencias, historial y nuevos turnos se editan en
Datos JSON. Los cambios invalidan el resultado previo. Exportar la entrada antes
de cerrar: no hay persistencia entre sesiones.

## Ejecutar

Desde la raíz del repositorio:

```powershell
python -m app.backend.server
```

En otra terminal:

```powershell
cd app/frontend
npm install
npm run dev
```

Abrir la URL indicada por Vite; `/api` se redirige a `127.0.0.1:8000`.
Para usar únicamente Python, ejecutar `npm run build` y abrir
http://127.0.0.1:8000. El servidor distribuye los archivos compilados de `dist`.

## Contrato HTTP

- `GET /api/health`: estado del servicio.
- `GET /api/ejemplo`: `{problema, configuracion}` de demostración.
- `POST /api/validar`: valida `{problema, configuracion}`, devuelve `{valido: true}`.
- `POST /api/planificar`: misma entrada, devuelve el resultado del optimizador.

Errores JSON con `error`: 400 entrada inválida, 413 tamaño, 415 contenido,
409 optimizador ocupado, 500 error interno. Una propuesta no factible devuelve
200 con `factible: false` y diagnóstico. Planificación síncrona, una ejecución
simultánea; cerrar la página no cancela el cálculo.

Límites locales: cuerpo 2 MB, 367 días, 1500 turnos, 200 profesionales,
3000 plazas, población 100, generaciones 200 y torneo 100.
Servidor de desarrollo en loopback, sin autenticación ni base de datos;
no preparado para exposición pública.

## Verificación

`npm run build` compila el frontend. Desde la raíz,
`python -m unittest discover -s tests -v` comprueba el dominio y la API HTTP.
