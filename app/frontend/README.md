# Interfaz React y API local

La documentación ampliada de implementación está en el
[capítulo de interfaz y manual](../../documents/development/06_interfaz_y_manual.md)
y en el [contrato de datos, API y CLI](../../documents/development/05_datos_api_y_cli.md).

Los formularios permiten editar plantilla, disponibilidad, coberturas, historial y configuración. El selector de reparación ofrece el modo adaptativo, la prioridad por escasez de candidatos y el orden aleatorio. El editor JSON da acceso al problema completo. Los cambios en el problema o la configuración genética retiran el resultado anterior. Usa las descargas para conservar los datos al cerrar la sesión.

## Estructura del código

- `src/main.jsx` monta la aplicación. `src/App.jsx` coordina la navegación y el estado entre secciones.
- `src/pages/` contiene las pantallas de Cuadrante, Plantilla, Configuración y Datos JSON. Coberturas e Historial comparten `TurnosPage.jsx`.
- `src/features/` agrupa el calendario y su exportación, la recuperación de escenarios, la edición de disponibilidad y los campos de turno.
- `src/shared/` reúne los componentes reutilizables, el cliente HTTP, las utilidades JSON, las etiquetas y los estilos.

## Ejecutar

Desde la raíz del repositorio:

```powershell
python -m app.backend.server
```

En otra terminal:

```powershell
cd app/frontend
npm ci
npm run dev
```

Abrir la URL indicada por Vite; `/api` se redirige a `127.0.0.1:8000`.
Para usar únicamente Python, ejecutar `npm run build` y abrir
http://127.0.0.1:8000. El servidor distribuye los archivos compilados de `dist`.

## Contrato HTTP

La interfaz consulta `GET /api/ejemplo`, valida entradas con `POST /api/validar` e inicia trabajos con `POST /api/trabajos`. Consulta `GET /api/trabajos/{id}` para obtener el progreso y el resultado. Envía `POST /api/trabajos/{id}/cancelar` para cancelar y usa `POST /api/recuperar` al importar un escenario legado.

El calendario se consulta por bloques consecutivos de hasta siete días. La descarga local genera un PDF para un bloque o un ZIP con un PDF por bloque. «Exportar entrada» guarda el problema aplicado y «Exportar JSON» guarda el resultado.

Consultar el [contrato HTTP](../../documents/development/05_datos_api_y_cli.md) y el [manual](../../documents/development/06_interfaz_y_manual.md).

## Verificación

Desde este directorio, instala Chromium y ejecuta las pruebas con la distribución compilada.

```powershell
npx playwright install chromium --only-shell
npm run build
npm run test:e2e
```

Desde la raíz, `python -m unittest discover -s tests -v` comprueba el dominio, el optimizador y la API HTTP.
