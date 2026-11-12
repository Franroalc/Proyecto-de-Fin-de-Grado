# 02. Arquitectura y decisiones de implementación

[Índice](README.md) · [Modelo](03_modelo_y_restricciones.md)

## 1. Estructura general

La aplicación separa el modelo de planificación y la búsqueda de sus canales de entrada y salida. El núcleo no conoce peticiones HTTP, componentes React ni rutas de archivos. La serialización adapta JSON al dominio y transforma resultados a datos intercambiables. La CLI y el servidor utilizan las mismas funciones del optimizador.

```mermaid
flowchart TB
    U[Usuario] --> UI[React: main.jsx]
    UI --> CLIENTE[api.js: fetch]
    CLIENTE --> HTTP[server.py: HTTP local]
    CLI[main.py: CLI] --> JSON[serialization.py]
    HTTP --> JSON
    HTTP --> AG[genetic_algorithm.py]
    CLI --> AG
    JSON --> MODELO[models.py]
    AG --> OPS[utils.py]
    AG --> EVAL[fitness.py]
    OPS --> EVAL
    EVAL --> MODELO
    JSON --> RESULTADO[JSON y calendario]
```

El diagrama muestra responsabilidades principales, no todos los imports. Por ejemplo, `serialization.py` también utiliza `estado_dia` y el tipo `ResultadoAG`. No existe un servidor de base de datos ni un servicio independiente de optimización.

## 2. Responsabilidad por archivo

| Archivo | Responsabilidad | Elementos principales |
| --- | --- | --- |
| [models.py](../../app/backend/models.py) | Datos e invariantes del dominio | `Contrato`, `Enfermero`, `Turno`, `ProblemaPlanificacion` |
| [fitness.py](../../app/backend/fitness.py) | Evaluación y representación diaria | `calcular_fitness`, `tramos_diarios`, `estado_dia` |
| [utils.py](../../app/backend/utils.py) | Operadores de búsqueda | `seleccion_torneo`, `cruce`, `mutacion`, `reparar`, `generar_poblacion` |
| [genetic_algorithm.py](../../app/backend/genetic_algorithm.py) | Coordinación evolutiva y resultados | `ConfiguracionAG`, `ProgresoGeneracion`, `ResultadoAG`, `algoritmo_genetico` |
| [serialization.py](../../app/backend/serialization.py) | Frontera JSON y archivos | `problema_desde_dict`, `cargar_problema`, `resultado_a_dict`, `guardar_resultado` |
| [main.py](../../app/backend/main.py) | Argumentos y códigos de salida CLI | `main` |
| [__main__.py](../../app/backend/__main__.py) | Ejecución del paquete | Delega en `main` |
| [__init__.py](../../app/backend/__init__.py) | Exportaciones públicas del paquete | Tipos principales y `algoritmo_genetico` |
| [server.py](../../app/backend/server.py) | Rutas HTTP y distribución estática | `Handler`, `MAX_BODY`, `OPTIMIZER_LOCK` |
| [main.jsx](../../app/frontend/src/main.jsx) | Estado y pantallas del navegador | `App`, `NumberField`, `download` |
| [api.js](../../app/frontend/src/api.js) | Peticiones y errores del cliente | `api` |
| [styles.css](../../app/frontend/src/styles.css) | Presentación y adaptación de pantalla | Rejillas, tabla, estados de turno y consultas de medios |
| [vite.config.js](../../app/frontend/vite.config.js) | Desarrollo y proxy de API | Redirección `/api` al backend |

## 3. Secuencia de una planificación web

```mermaid
sequenceDiagram
    actor U as Usuario
    participant R as App React
    participant H as Handler HTTP
    participant S as Serialización
    participant G as Algoritmo genético
    participant F as Evaluador
    U->>R: Generar cuadrante
    R->>H: POST /api/planificar
    H->>S: problema_desde_dict
    S-->>H: ProblemaPlanificacion
    H->>H: Validar configuración y límites
    H->>H: Adquirir bloqueo sin esperar
    alt Optimizador ocupado
        H-->>R: 409 con error
    else Disponible
        H->>G: algoritmo_genetico(problema, config)
        loop Inicialización y generaciones
            G->>F: Evaluar individuos y candidatos
            F-->>G: Incumplimientos y coste
        end
        G-->>H: ResultadoAG
        H->>S: resultado_a_dict
        S-->>H: Resultado JSON
        H->>H: Liberar bloqueo
        H-->>R: 200 con propuesta
        R-->>U: Calendario y diagnóstico
    end
```

La respuesta HTTP llega cuando termina el cálculo. La evolución que se presenta en pantalla es el historial ya completado, no una transmisión de progreso en tiempo real. La API de validación comparte el análisis de entrada y los límites, pero termina antes de adquirir el bloqueo o ejecutar el algoritmo.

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

En la CLI los archivos JSON son la frontera persistente. El servidor web recibe un problema en cada petición y devuelve un resultado; no lo guarda automáticamente. El navegador conserva sus cambios en memoria hasta recargar o cerrar, salvo exportación manual.

El servidor puede atender varios hilos HTTP. Un `Lock` global impide dos llamadas simultáneas al optimizador dentro del mismo proceso. La adquisición no bloqueante devuelve 409 cuando está ocupado, en vez de mantener una cola. No coordina procesos distintos y no proporciona un identificador de trabajo, recuperación tras reinicio o cancelación.

El bloqueo se libera mediante `finally`, incluso si ocurre una excepción durante la búsqueda o la serialización. La validación de entrada sucede antes de adquirirlo. Por ello, una entrada inválida puede recibir 400 aunque haya una búsqueda activa.

## 6. Fronteras de validación

1. El navegador transforma campos numéricos y JSON, pero sus controles no constituyen la validación definitiva.
2. `Handler` comprueba ruta, tipo de contenido y tamaño; después analiza JSON y aplica límites de servicio.
3. `problema_desde_dict` convierte fechas, horas, enumeraciones y conjuntos, y rechaza campos desconocidos en los objetos que inspecciona.
4. Las entidades verifican invariantes como IDs únicos, horizonte, duración de guardias o fracción de jornada.
5. `calcular_fitness` exige un cromosoma de longitud correcta con IDs conocidos y evalúa una asignación concreta.

Validar la estructura, comprobar una propuesta y encontrar una propuesta factible son operaciones distintas. Esta separación es una idea central para explicar la arquitectura en la memoria.

## 7. Alternativas para discutir en la memoria

Como análisis del diseño, una representación binaria persona-turno podría facilitar una formulación exacta, pero necesitaría restricciones explícitas sobre cobertura y multiplicidad. La representación por plazas actual incorpora el número solicitado de asignaciones en la propia longitud del individuo.

Un evaluador incremental reduciría recomputaciones, a cambio de mantener acumuladores coherentes al modificar genes. Una arquitectura con cola de trabajos permitiría consultar progreso y cancelar, a cambio de estado adicional. Una base de datos permitiría conservar escenarios, pero exigiría definir versiones, integridad y políticas de acceso.

Estas alternativas no se han comparado experimentalmente en esta revisión. Deben presentarse como posibles evoluciones y compensaciones del diseño, no como tecnologías descartadas tras un estudio que no se ha realizado.
