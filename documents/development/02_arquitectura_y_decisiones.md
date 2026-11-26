# 02. Arquitectura y decisiones de implementación

[Índice](README.md) · [Modelo](03_modelo_y_restricciones.md)

## 1. Estructura general

La aplicación separa el modelo de planificación y la búsqueda de sus canales de entrada y salida. El núcleo no conoce peticiones HTTP, componentes React ni rutas de archivos. La serialización adapta JSON al dominio y transforma resultados a datos intercambiables. La CLI y el servidor utilizan las mismas funciones del optimizador.

```mermaid
flowchart TB
    U[Usuario] --> UI[React: App.jsx]
    UI --> CLIENTE[api.js: fetch]
    CLIENTE --> HTTP[server.py: HTTP local]
    CLI[main.py: CLI] --> JSON[serialization.py]
    HTTP --> JSON
    HTTP --> AG[genetic_algorithm.py]
    HTTP --> JOBS[trabajos.py]
    JOBS --> AG
    HTTP --> REC[recuperacion.py]
    REC --> EVAL[fitness.py]
    REC --> JSON
    CLI --> AG
    JSON --> MODELO[models.py]
    AG --> OPS[operators.py]
    AG --> EVAL
    OPS --> INC[incremental.py]
    INC --> MODELO
    EVAL --> MODELO
    JSON --> RESULTADO[JSON y calendario]
```

La capa `algorithm/` depende de `domain/`. Los adaptadores de `io/` utilizan el dominio y los tipos del algoritmo. La CLI y la API reúnen estas piezas para ejecutar el flujo de planificación.

## 2. Responsabilidad por archivo

| Archivo | Responsabilidad | Elementos principales |
| --- | --- | --- |
| [models.py](../../app/backend/domain/models.py) | Datos, invariantes y propiedades precalculadas de la instancia | `Contrato`, `Enfermero`, `Turno`, `ProblemaPlanificacion` |
| [fitness.py](../../app/backend/domain/fitness.py) | Evaluación y representación diaria | `calcular_fitness`, `tramos_diarios`, `estado_dia` |
| [operators.py](../../app/backend/algorithm/operators.py) | Operadores de búsqueda | `seleccion_torneo`, `cruce`, `mutacion`, `reparar`, `generar_poblacion` |
| [incremental.py](../../app/backend/algorithm/incremental.py) | Calendarios parciales, evaluación por cambios y reversión | `EstadoReparacion`, `CalendarioPersona` |
| [genetic_algorithm.py](../../app/backend/algorithm/genetic_algorithm.py) | Evolución, caché de evaluaciones y resultados | `ConfiguracionAG`, `ProgresoGeneracion`, `ResultadoAG`, `algoritmo_genetico` |
| [serialization.py](../../app/backend/io/serialization.py) | Frontera JSON y archivos | `problema_desde_dict`, `cargar_problema`, `resultado_a_dict`, `guardar_resultado` |
| [recuperacion.py](../../app/backend/io/recuperacion.py) | Lectura de resultados archivados | `recuperar_ejecucion` |
| [main.py](../../app/backend/main.py) | Argumentos y códigos de salida CLI | `main` |
| [__main__.py](../../app/backend/__main__.py) | Ejecución del paquete | Delega en `main` |
| [__init__.py](../../app/backend/__init__.py) | Exportaciones públicas del paquete | Tipos principales y `algoritmo_genetico` |
| [server.py](../../app/backend/server.py) | Rutas HTTP y distribución estática | `Handler`, `MAX_BODY`, `OPTIMIZER_LOCK` |
| [trabajos.py](../../app/backend/trabajos.py) | Hilo de cálculo, progreso y cancelación | `Trabajo`, `iniciar`, `consultar` |
| [main.jsx](../../app/frontend/src/main.jsx) | Punto de entrada de React | Montaje de `App` |
| [App.jsx](../../app/frontend/src/App.jsx) | Navegación, estado compartido y coordinación de la planificación | `App` |
| [pages/](../../app/frontend/src/pages/) | Pantallas del navegador | Cuadrante, plantilla, turnos, configuración y datos JSON |
| [api.js](../../app/frontend/src/shared/api.js) | Peticiones y errores del cliente | `api` |
| [styles.css](../../app/frontend/src/shared/styles.css) | Presentación y adaptación de pantalla | Rejillas, tabla, estados de turno y consultas de medios |
| [vite.config.js](../../app/frontend/vite.config.js) | Desarrollo y proxy de API | Redirección `/api` al backend |

## 3. Secuencia de una planificación web

1. React carga el ejemplo o valida una entrada editada.
2. El cliente envía problema, configuración y límite a `POST /api/trabajos`.
3. El servidor valida la petición, adquiere el bloqueo compartido con la API síncrona e inicia un hilo de trabajo.
4. React consulta el estado cada 500 ms y puede solicitar cancelación. El núcleo publica progreso y comprueba si se solicitó cancelar o si venció el plazo.
5. Al completar el trabajo se serializa el resultado. El cliente lo muestra en bloques de siete días y genera localmente sus descargas.

## 4. Decisiones técnicas y consecuencias

### Dominio mediante dataclasses

Las entidades usan `@dataclass(frozen=True)`. Esto simplifica su construcción, comparación y exportación de metadatos, y evita reasignar atributos accidentalmente. Tuplas y `frozenset` representan colecciones del modelo. El cromosoma también es una tupla: cruce y mutación devuelven otros valores y no editan a los progenitores.

La inmutabilidad no es profunda para cualquier objeto: `Evaluacion.desglose_blandas` sigue siendo un diccionario. Además, las anotaciones de Python no validan por sí solas todos los tipos construidos directamente. Los consumidores externos deben pasar por el adaptador o respetar explícitamente el contrato de las entidades.

### Identificadores estables

Los genes almacenan IDs de texto, no índices de la lista de plantilla. Así, el significado de una asignación se mantiene al reorganizar la presentación de los profesionales. Sin embargo, modificar el orden de entrada sí puede cambiar las decisiones aleatorias y la trayectoria de búsqueda con una misma semilla.

### Evaluador compartido

La reparación consulta el mismo `calcular_fitness` que la selección. De esta forma no existe un segundo conjunto independiente de reglas de factibilidad que pueda divergir del diagnóstico final. El precio es computacional: se recalcula la evaluación completa muchas veces, incluso para probar una sola asignación.

### Prioridad lexicográfica

Se comparan parejas `(número de incumplimientos, coste blando)`. Esta decisión hace que una solución sin infracciones tenga prioridad sobre cualquiera con infracciones, independientemente de los pesos blandos. La comparación no construye un frente de Pareto: las preferencias y las tres medidas de equidad sí se agregan en un único coste ponderado.

### Biblioteca estándar en el backend

La ejecución utiliza `dataclasses`, `datetime`, `random`, `json`, `argparse`, `http.server` y otras bibliotecas estándar. [pyproject.toml](../../pyproject.toml) declara Python >= 3.11 y ninguna dependencia externa de ejecución. `setuptools>=68` es un requisito del sistema de construcción del paquete, no una librería del algoritmo.

La API usa `ThreadingHTTPServer`. Es adecuada para el alcance local implementado, pero no aporta por sí sola gestión de usuarios, trabajos en segundo plano, persistencia o límites de tiempo de cálculo. Añadir un framework web en el futuro cambiaría el adaptador HTTP; no exige reescribir el dominio.

### React y Vite

[package.json](../../app/frontend/package.json) declara React y React DOM `^19.1.0`, y Vite `^6.3.0`. Son rangos de versiones; las versiones instaladas utilizadas en la comprobación se registran en el [manifiesto de evidencias](evidencias/verificacion.json). Vite sirve el código durante el desarrollo y genera archivos estáticos para el servidor Python. El proxy evita configurar URLs distintas en `api.js`.

El estado se conserva con `useState`; la carga inicial utiliza `useEffect`. No existe una librería de estado global ni un router. La selección de pestaña determina qué sección se renderiza dentro de `App`.

## 5. Persistencia y concurrencia

La CLI y la interfaz intercambian archivos JSON. El navegador mantiene temporalmente los datos y el cuadrante. La API conserva en memoria hasta cuatro trabajos recientes y el bloqueo admite una búsqueda activa por proceso. La recuperación de escenarios legados reevalúa las asignaciones sin volver a ejecutar el algoritmo.

La exportación de PDF y ZIP se ejecuta en el navegador. El núcleo de planificación trabaja con el horizonte completo y el cliente divide el resultado en bloques de hasta siete días para consultar e imprimir el calendario.

## 6. Fronteras de validación

1. El navegador transforma campos numéricos y JSON, pero sus controles no constituyen la validación definitiva.
2. `Handler` comprueba ruta, tipo de contenido y tamaño; después analiza JSON y aplica límites de servicio.
3. `problema_desde_dict` convierte fechas, horas, enumeraciones y conjuntos, y rechaza campos desconocidos en los objetos que inspecciona.
4. Las entidades verifican invariantes como IDs únicos, horizonte, duración de guardias o fracción de jornada.
5. `calcular_fitness` exige un cromosoma de longitud correcta con IDs conocidos y evalúa una asignación concreta.

Validar la estructura, comprobar una propuesta y encontrar una propuesta factible son operaciones distintas. Esta separación es una idea central para explicar la arquitectura en la memoria.

## 7. Alternativas para discutir en la memoria

Como análisis del diseño, una representación binaria persona-turno podría facilitar una formulación exacta, pero necesitaría restricciones explícitas sobre cobertura y multiplicidad. La representación por plazas actual incorpora el número solicitado de asignaciones en la propia longitud del individuo.

La reparación mantiene acumuladores incrementales por profesional y sus pruebas contrastan cada cambio con el evaluador completo. La [guía del algoritmo](04_algoritmo_genetico.md) detalla ese recorrido. Una cola de espera para solicitudes pendientes requeriría definir prioridades y caducidad. Una base de datos de escenarios exigiría definir versiones e integridad.
