# 05. Contratos de datos, API HTTP y línea de comandos

[Índice](README.md) · [Interfaz](06_interfaz_y_manual.md)

Fuentes: [serialization.py](../../app/backend/io/serialization.py), [server.py](../../app/backend/server.py) y [main.py](../../app/backend/main.py).

## 1. Problema, petición y resultado son formatos distintos

El archivo de entrada CLI y el archivo importado por la interfaz contienen directamente el problema. Una petición HTTP de validación o planificación envuelve ese problema en `{ "problema": ..., "configuracion": ... }`. El archivo exportado como resultado contiene asignaciones y evaluación, y no se puede utilizar directamente como nueva entrada.

El problema no tiene un campo de versión aceptado. La salida sí incluye `version_esquema: 1`. Añadir arbitrariamente `version_esquema` al problema provoca rechazo por campo desconocido.

## 2. Diccionario de la entrada

### Objeto raíz

| Campo | Tipo JSON | Obligatorio | Significado o valor por omisión |
| --- | --- | --- | --- |
| `inicio` | Texto de fecha | Sí | Primer día del horizonte |
| `fin` | Texto de fecha | Sí | Último día, inclusivo |
| `enfermeros` | Lista de objetos | Sí | Plantilla; puede estar vacía |
| `turnos` | Lista de objetos | Sí | Demanda; puede estar vacía |
| `restricciones` | Objeto | No | Valores de `Restricciones()` |
| `historial` | Lista | No | Lista vacía |

Para interoperabilidad se utilizan fechas `AAAA-MM-DD` y horas `HH:MM`. Los adaptadores emplean `date.fromisoformat` y `time.fromisoformat`. Las horas con zona horaria se rechazan en `Turno`.

### Profesional y contrato

| Campo de profesional | Tipo | Valor por omisión |
| --- | --- | --- |
| `id` | Texto no vacío, único | Obligatorio |
| `nombre` | Texto no vacío | Obligatorio |
| `contrato` | Objeto | Contrato completo sin máximos activados |
| `competencias` | Lista de textos no vacíos | `[]` |
| `ausencias` | Lista de ausencias | `[]` |
| `preferencias` | Lista de preferencias | `[]` |

El contrato admite `fraccion_jornada` —número en `(0, 1]`, por defecto 1—, `max_horas_semanales`, `max_horas_mensuales`, `max_horas_anuales` —números no negativos o `null`— y `max_turnos_periodo` —entero no negativo o `null`—. Los cuatro máximos se desactivan por omisión. Los validadores numéricos rechazan booleanos usados como números y valores no finitos.

Una ausencia exige `inicio` y `fin`; `motivo` es opcional, con valor `no_disponible`. Los motivos admitidos son `vacaciones`, `permiso`, `baja` y `no_disponible`. Una preferencia exige `fecha` y `tipo`, y admite `peso`, por defecto 1. El tipo de preferencia puede ser M/T/N/G12/G24/S/D.

### Turno

| Campo | Tipo | Valor por omisión o condición |
| --- | --- | --- |
| `id` | Texto no vacío | Obligatorio y único en los turnos nuevos |
| `fecha` | Fecha | Obligatoria, dentro del horizonte para turnos nuevos |
| `tipo` | Texto enumerado | M, T, N, G12 o G24 |
| `hora_inicio` | Hora | Obligatoria, sin zona horaria |
| `duracion_horas` | Número | Obligatorio, mayor que 0 y <= 24 |
| `cobertura_minima` | Entero | 1; puede ser 0 |
| `competencias_requeridas` | Lista de textos | `[]` |
| `cuenta_como_noche` | Booleano | `false`; N siempre cuenta como noche |
| `festivo` | Booleano | `false` |

G12 y G24 exigen sus duraciones exactas. Las competencias se convierten a `frozenset`; repetir una etiqueta no aumenta la exigencia. El código no normaliza mayúsculas ni espacios de las etiquetas válidas: conviene utilizar un catálogo consistente.

### Historial y restricciones

Cada registro histórico tiene `enfermero_id` y un objeto `turno` con el formato anterior. La persona debe existir y la fecha de comienzo ser anterior a `inicio`. Una entrada histórica con cobertura 1 no crea una plaza pendiente: únicamente representa una asignación fija.

Los campos y valores de `restricciones` están en [Modelo y restricciones](03_modelo_y_restricciones.md). Los descansos y pesos son números finitos no negativos. `max_noches_consecutivas` es entero >= 0; cero impide añadir noches sin infracción. `max_dias_consecutivos` es entero >= 1. Escribir `null` en estos campos no los desactiva.

## 3. Ejemplo mínimo completo

Esta instancia muestra un turno de mañana, una ausencia posterior y una preferencia. El JSON se puede guardar como `examples/minimo.json` para usarlo desde la CLI; ese nombre es una propuesta de archivo, no un archivo incluido por defecto.

```json
{
  "inicio": "2026-09-14",
  "fin": "2026-09-14",
  "enfermeros": [
    {
      "id": "ENF-01",
      "nombre": "Profesional de ejemplo",
      "contrato": {
        "fraccion_jornada": 1,
        "max_horas_semanales": 35,
        "max_turnos_periodo": 1
      },
      "competencias": ["urgencias"],
      "ausencias": [
        {"inicio": "2026-09-15", "fin": "2026-09-15", "motivo": "vacaciones"}
      ],
      "preferencias": [
        {"fecha": "2026-09-14", "tipo": "M", "peso": 2}
      ]
    }
  ],
  "turnos": [
    {
      "id": "M-2026-09-14",
      "fecha": "2026-09-14",
      "tipo": "M",
      "hora_inicio": "08:00",
      "duracion_horas": 7,
      "cobertura_minima": 1,
      "competencias_requeridas": ["urgencias"]
    }
  ],
  "restricciones": {"descanso_minimo_horas": 12},
  "historial": []
}
```

Las ausencias fuera del horizonte son válidas. Los campos omitidos utilizan los valores del modelo. Estos números ilustran el formato, no una política laboral validada.

## 4. Diccionario del resultado

| Campo | Contenido |
| --- | --- |
| `version_esquema` | Entero 1 |
| `estado` | `factible` o `sin_solucion_factible_encontrada` |
| `factible` | Booleano derivado de la ausencia de incumplimientos |
| `horizonte` | Fechas `inicio` y `fin` |
| `configuracion` | Todos los parámetros efectivos del algoritmo |
| `restricciones` | Parámetros efectivos del evaluador |
| `evaluacion` | Lista de incumplimientos, penalización blanda y desglose |
| `duracion_segundos` | Tiempo interno del algoritmo |
| `generaciones_ejecutadas` | Índice de la última generación evaluada |
| `evolucion` | Registros con generación, incumplimientos duros y coste blando |
| `asignaciones` | Una entrada por plaza, incluidas las vacantes |
| `calendario` | Una entrada por persona con nombre, ID y diccionario de días |

Una asignación contiene `puesto` —índice desde cero—, `turno_id`, `enfermero_id` —o `null`—, `inicio`, `fin` y `tipo`. Las fechas y horas de una asignación se exportan juntas en formato ISO sin zona horaria. Varias plazas pueden compartir el mismo `turno_id`.

Cada incumplimiento contiene `codigo`, `detalle`, `enfermero_id` y `turno_id`; los contextos no aplicables son `null`. No se exporta directamente el campo `clave`: puede reconstruirse contando incumplimientos y leyendo la penalización blanda.

El calendario representa cada fecha mediante una lista, por ejemplo `["M"]`, `["S"]` o `["D"]`. Admitir una lista evita imponer una restricción estructural de un solo comienzo diario. La compatibilidad de varios turnos depende de los intervalos y las reglas configuradas.

`guardar_resultado` crea directorios padres, escribe UTF-8, conserva caracteres Unicode e impide serializar NaN o infinitos con `allow_nan=False`. Sobrescribe un archivo de salida existente. La CLI impide usar la misma ruta resuelta para entrada y salida; no mantiene versiones de resultados.

## 5. API HTTP

| Método y ruta | Entrada | Respuesta normal |
| --- | --- | --- |
| `GET /api/health` | Ninguna | `200 {"estado": "ok"}` |
| `GET /api/ejemplo` | Ninguna | `200 {"problema": ..., "configuracion": ...}` |
| `POST /api/validar` | Problema y configuración | `200 {"valido": true}` |
| `POST /api/planificar` | Problema y configuración | `200` con el resultado |
| `POST /api/trabajos` | Problema, configuración y límite opcional | `202 {"id": "..."}` |
| `GET /api/trabajos/{id}` | Identificador | `200` con el estado del trabajo |
| `POST /api/trabajos/{id}/cancelar` | Identificador | `200` con el estado actual y solicitud de cancelación si sigue ejecutándose |
| `POST /api/recuperar` | Problema, configuración y ejecución archivada opcional | `200` con configuración normalizada y resultado reconstruido o nulo |

El ejemplo HTTP lee el JSON incluido y crea `ConfiguracionAG(semilla=42)`. El campo `problema` es obligatorio en las operaciones con datos. Omitir `configuracion` aplica los valores de `ConfiguracionAG()`. El campo `reparacion` acepta `adaptativa` (valor predeterminado), `aleatoria` y `mrv`. En `/api/recuperar`, si la configuración archivada omite ese campo, se usa `aleatoria` por compatibilidad. Para crear un trabajo se admite también `limite_segundos`, un entero entre 1 y 3600 que vale 300 por defecto. Para recuperar una ejecución se admite `ejecucion` con `genes`, `evolucion` y `duracion_segundos`. Un valor nulo u omitido permite recuperar solo los ajustes. El servidor reevalúa los genes y comprueba que la secuencia de generaciones sea consecutiva y que su última clave coincida con la evaluación reconstruida.

El estado del trabajo incluye `id`, `estado` y `progreso`, que puede ser nulo al inicio. Los estados son `ejecutando`, `completo`, `cancelado`, `tiempo_agotado` y `error`. Solo `completo` incorpora `resultado`. Un identificador desconocido devuelve 404. El registro conserva hasta cuatro trabajos en memoria y se pierde al detener el servidor.

Los POST con datos de planificación exigen `Content-Type: application/json` y una longitud entre 1 y 2 000 000 bytes según `Content-Length`. El límite es decimal; no son 2 MiB. El código no ofrece soporte específico para cuerpos enviados por transferencia fragmentada sin longitud.

### Límites del servicio local

| Magnitud | Máximo |
| --- | --- |
| Horizonte inclusivo | 367 días |
| Objetos de turno nuevos | 1500 |
| Profesionales | 200 |
| Plazas nuevas | 3000 |
| Población | 100 |
| Generaciones configuradas | 200 |
| Tamaño de torneo | 100 |

El límite de días procede de rechazar una diferencia `fin - inicio` mayor que 366: con extremos inclusivos se admiten 367 fechas. No hay un límite específico de registros históricos, preferencias o ausencias, aparte del tamaño del cuerpo. Estos límites se aplican tanto al endpoint de validar como al de planificar, y no constituyen una promesa de rendimiento.

### Errores y estados

| Estado HTTP | Causa | Interpretación |
| --- | --- | --- |
| 400 | JSON, estructura, valores o límites no admitidos | Corregir la petición |
| 404 | Endpoint o archivo estático inexistente | Revisar ruta o compilación |
| 409 | Bloqueo de optimización ocupado | Hay otra planificación activa en el proceso |
| 413 | Longitud declarada fuera del intervalo permitido | Revisar cuerpo de petición |
| 415 | Tipo de contenido incorrecto | Enviar JSON |
| 500 | Excepción durante optimización o serialización | Fallo interno; se devuelve un mensaje genérico |

Los errores controlados contienen `{ "error": "..." }`. Los métodos que `Handler` no implementa, como PUT, quedan a cargo de `BaseHTTPRequestHandler`; no forman parte de este contrato JSON.

Una propuesta no factible sigue siendo una ejecución correcta del servicio y devuelve HTTP 200. El cliente debe consultar `factible`, no deducir factibilidad a partir de `response.ok`. `/api/validar` tampoco comprueba que la plantilla pueda satisfacer toda la demanda.

Las respuestas JSON incluyen `Cache-Control: no-store`. La distribución estática resuelve la ruta dentro de `app/frontend/dist` y comprueba que no escape de ese directorio. No existe fallback general a `index.html` para rutas desconocidas.

### Ejemplo de invocación desde PowerShell

Con el servidor iniciado en otra terminal, desde la raíz del proyecto:

```powershell
$instanciaTFG = Get-Content -LiteralPath examples/urgencias_semana.json -Raw -Encoding UTF8 | ConvertFrom-Json
$peticionTFG = @{
    problema = $instanciaTFG
    configuracion = @{ tam_poblacion = 6; generaciones = 5; elitismo = 1; semilla = 42 }
} | ConvertTo-Json -Depth 30
$cuerpoTFG = [System.Text.Encoding]::UTF8.GetBytes($peticionTFG)
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/validar -Method Post -ContentType 'application/json; charset=utf-8' -Body $cuerpoTFG
$resultadoTFG = Invoke-RestMethod -Uri http://127.0.0.1:8000/api/planificar -Method Post -ContentType 'application/json; charset=utf-8' -Body $cuerpoTFG
$resultadoTFG.factible
$resultadoTFG.evaluacion
```

## 6. Línea de comandos

```powershell
python -m app.backend --entrada examples/urgencias_semana.json --salida output/cuadrante.json --semilla 42 --poblacion 30 --generaciones 50 --elitismo 2 --torneo 3 --cruce 0.85 --mutacion 0.08 --paciencia 15 --reparacion adaptativa
```

| Argumento | Campo equivalente o función |
| --- | --- |
| `--entrada` | Ruta del problema JSON; por defecto el ejemplo resuelto desde el paquete |
| `--salida` | Ruta del resultado; por defecto `output/cuadrante.json` respecto al directorio actual |
| `--semilla` | `semilla`, por defecto 42 |
| `--poblacion` | `tam_poblacion` |
| `--generaciones` | `generaciones` |
| `--elitismo` | `elitismo` |
| `--torneo` | `tam_torneo` |
| `--cruce` | `prob_cruce` |
| `--mutacion` | `prob_mutacion` |
| `--paciencia` | `paciencia` |
| `--reparacion` | `reparacion` admite `adaptativa`, `aleatoria` o `mrv` |

Los códigos de salida son 0 para propuesta factible, 1 si no se encuentra una factible y 2 para errores de argumentos, entrada, configuración o archivos capturados por la CLI. En el segundo caso también se guarda el resultado. La ayuda se consulta con `python -m app.backend --help`.

La lectura de archivos acepta UTF-8 con o sin BOM mediante `utf-8-sig`. No hay argumentos para configurar un tiempo máximo ni una población inicial externa. La CLI requiere ejecutar el paquete con sus imports resueltos; el recorrido documentado parte de la raíz del repositorio.

## 7. Uso como biblioteca Python

```python
from app.backend import ConfiguracionAG, algoritmo_genetico
from app.backend.io.serialization import cargar_problema, resultado_a_dict

problema = cargar_problema("examples/urgencias_semana.json")
config = ConfiguracionAG(tam_poblacion=6, generaciones=5, elitismo=1, semilla=42)
resultado = algoritmo_genetico(problema, config)
print(resultado.evaluacion.clave)
documento = resultado_a_dict(resultado, problema)
```

Esta integración no necesita iniciar HTTP ni compilar React. Sirve para experimentos y futuras interfaces que utilicen el mismo dominio.
