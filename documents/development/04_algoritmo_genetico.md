# 04. Implementación del algoritmo genético

[Índice](README.md) · [Datos, API y CLI](05_datos_api_y_cli.md)

Fuentes: [genetic_algorithm.py](../../app/backend/algorithm/genetic_algorithm.py), [operators.py](../../app/backend/algorithm/operators.py) y [fitness.py](../../app/backend/domain/fitness.py).

## 1. Enfoque y representación

La implementación combina búsqueda poblacional con reconstrucción constructiva de individuos. Cada cromosoma tiene un gen por plaza requerida. Los operadores genéticos exploran asignaciones y la reparación intenta conservar aquellas compatibles con las restricciones duras, completando las demás cuando puede.

Las propuestas pueden contener vacantes. Esto permite representar una planificación parcial y conservar información útil incluso cuando la búsqueda no obtiene cobertura completa. No se fuerza una asignación inválida para aparentar que todas las plazas están cubiertas.

El orden de genes se obtiene del orden de `problema.turnos` y de sus coberturas. No se ordenan cronológicamente antes de aplicar el cruce. Si la entrada está ordenada por fecha, un segmento suele corresponder a un bloque temporal, pero esto es una propiedad de los datos, no una garantía del operador.

## 2. Configuración y validación

| Campo | Valor por defecto | Condición del núcleo |
| --- | --- | --- |
| `tam_poblacion` | 30 | Entero >= 2 |
| `generaciones` | 50 | Entero >= 0 |
| `prob_cruce` | 0.85 | Número finito entre 0 y 1 |
| `prob_mutacion` | 0.08 | Número finito entre 0 y 1 |
| `elitismo` | 2 | Entero >= 1 y menor que la población |
| `tam_torneo` | 3 | Entero >= 1 |
| `paciencia` | 15 | Entero >= 1 |
| `semilla` | `None` | Entero o `None` |

La CLI y el ejemplo HTTP utilizan semilla 42 por defecto; el constructor `ConfiguracionAG()` no. El servidor añade máximos de población, generaciones y torneo, descritos en el contrato HTTP. Esos máximos no se aplican a llamadas directas al núcleo.

Con `generaciones = 0` se construye y evalúa la población inicial. No se ejecutan cruces posteriores, pero la inicialización ya incluye reparación, comprobación de restricciones y balance de carga.

## 3. Inicialización constructiva aleatoria

`generar_poblacion` crea un cromosoma vacío y llama repetidamente a `reparar`. No genera primero una matriz aleatoria sin restricciones. La diversidad aparece al barajar el orden de plazas y el orden inicial de los candidatos.

Cada individuo se construye de forma independiente con el mismo objeto generador aleatorio. No se eliminan duplicados de la población. Una instancia muy restringida puede producir numerosos individuos iguales; aumentar el tamaño poblacional no garantiza aumentar la diversidad efectiva.

## 4. Selección por torneo

`seleccion_torneo` elige sin reemplazo `min(k, tamaño de población)` índices y devuelve el individuo de menor clave. La muestra es local a cada torneo: los dos progenitores pueden ser la misma persona de la población en dos torneos distintos.

Si `k` supera la población, participa toda ella. En caso de empate se conserva el primero según el orden de los índices muestreados. Un torneo mayor tiende a favorecer individuos con mejor evaluación, pero sus efectos concretos sobre diversidad y convergencia deben medirse.

## 5. Cruce de un punto

Para longitud `L >= 2` se escoge un punto entero entre 1 y `L - 1`. El hijo combina el prefijo del primer progenitor con el sufijo del segundo:

```text
padre: (A, B, C | D, E)
madre: (F, G, H | I, J)
hijo:  (A, B, C | I, J)
```

El operador devuelve un solo descendiente. Para cero o un gen devuelve el primer progenitor. Se comprueba que ambos tengan la misma longitud. Aunque los progenitores sean factibles, combinar fragmentos puede producir solapamientos, exceso horario o rachas; la reparación posterior atiende esos conflictos.

Con probabilidad `1 - prob_cruce` se utiliza directamente el primer progenitor como punto de partida. Aun así, se aplica mutación y reparación.

## 6. Mutación

Cada posición tiene probabilidad independiente `prob_mutacion` de recibir un elemento aleatorio de `ids + (None,)`. La elección puede coincidir con el valor previo, por lo que la probabilidad de modificación efectiva es menor o igual que la probabilidad configurada. Incluir `None` permite introducir vacantes que después se intentan reconstruir.

El operador devuelve una nueva tupla y no cambia el progenitor. La mutación aislada no comprueba ausencias, competencias ni descansos; esas reglas se aplican en la reparación. Con probabilidad cero aún puede cambiar el descendiente durante la reconstrucción, según los conflictos y el orden procesado.

## 7. Reparación constructiva

La reparación es una parte central del comportamiento del sistema:

```text
solucion = todas las plazas vacantes
orden = índices de plazas barajados
carga de cada profesional = 0
para cada plaza i en orden:
    candidatos = personas con competencias y sin ausencia en ese turno
    barajar candidatos
    ordenar por:
        1. preferencia por el gen original de esa plaza
        2. horas ya colocadas / fracción de jornada
    base = número de incumplimientos de solucion
    para cada candidato:
        asignar temporalmente candidato a i
        si el número de incumplimientos es menor que base:
            acumular la duración del turno en su carga
            aceptar y pasar a la siguiente plaza
        en otro caso:
            volver a dejar i vacante
devolver solucion como tupla
```

Se empieza desde cero, no se modifica el individuo recibido en el mismo lugar. El gen original tiene prioridad cuando está entre los candidatos, aunque otro profesional tenga menos carga. La carga utilizada es la de las asignaciones ya aceptadas en esta reconstrucción, sin historial.

La ordenación de candidatos es estable. Como se barajan previamente, los empates en preferencia por el gen y carga relativa se resuelven con diversidad aleatoria.

### Por qué protege la factibilidad de las asignaciones aceptadas

La solución vacía contiene faltas de cobertura. Añadir una persona elimina exactamente una de ellas. La aceptación exige que el recuento total disminuya: una nueva infracción compensaría esa reducción y haría rechazar al candidato. Con las reglas actuales y el historial tratado como fijo, la reconstrucción conserva como único tipo de incumplimiento las vacantes pendientes.

Esta propiedad depende de las reglas presentes. Si se añade una regla no monótona —por ejemplo, una obligación que desaparece únicamente al completar un bloque de varios turnos— habrá que revisar el criterio de aceptación y su argumento. La reparación no debe describirse como correcta para cualquier conjunto futuro de restricciones.

### Limitaciones de la reparación

No hay retroceso sobre decisiones aceptadas, intercambio local entre personas ni búsqueda exhaustiva de candidatos combinados. Si una asignación temprana bloquea otra plaza, la pasada puede dejar un hueco aun existiendo una distribución completa. Otro orden, otra mutación o una generación posterior pueden resolverlo, sin garantía.

La reparación no minimiza directamente el coste blando al probar candidatos: el criterio de aceptación solo compara incumplimientos duros. El balance de horas influye en su orden, mientras que preferencias y equidad completa actúan principalmente a través de la selección de individuos.

## 8. Bucle evolutivo y parada

```text
crear Random(semilla)
construir población inicial
mejor_clave = sin valor
estancamiento = 0
para g desde 0 hasta generaciones, inclusive:
    evaluar cada individuo
    ordenar por (incumplimientos, coste blando)
    registrar el mejor de esta generación
    si hay mejora estricta: actualizar mejor_clave y reiniciar estancamiento
    si no: incrementar estancamiento
    si g es el máximo, la clave es (0, 0) o se agota paciencia: terminar
    copiar los individuos de élite
    hasta completar la nueva población:
        seleccionar dos progenitores por torneo
        cruzar según probabilidad
        mutar y reparar
        añadir el descendiente
    sustituir la población
devolver mejor, evaluación, historial, duración y configuración
```

La generación 0 aparece en la evolución. Si la última generación es 24, existen 25 registros. `generaciones_ejecutadas` exporta el último índice, no la longitud del historial.

El elitismo conserva al menos un individuo; por eso la mejor clave no debería empeorar entre generaciones. La prueba de reproducibilidad comprueba esta monotonía en la instancia de ejemplo. Los empates no reinician la paciencia. Una solución factible con coste positivo no termina por factibilidad sola: puede seguir buscando mejoras blandas.

La salida no contiene un campo explícito de motivo de parada. En un análisis puede inferirse comparando configuración y evolución, teniendo en cuenta que varias condiciones podrían cumplirse a la vez. No debe presentarse esa inferencia como un dato exportado por el programa.

La ejecución web añade comprobaciones cooperativas de cancelación y tiempo durante la búsqueda. El trabajo publica la mejor clave de cada generación disponible. Una interrupción entrega el estado terminal y libera el bloqueo, sin devolver un cuadrante parcial. El límite de tiempo es un ajuste del trabajo HTTP, independiente de los criterios de parada de la configuración genética.

## 9. Aleatoriedad y reproducibilidad

`Random(config.semilla)` se crea dentro de cada ejecución y se pasa a todos los operadores. No se usa el generador global ni se siembra desde otros módulos. Con los mismos datos en el mismo orden, configuración, código y entorno, la secuencia de decisiones es reproducible.

`perf_counter()` mide la inicialización y el bucle hasta construir el resultado. Excluye la lectura del archivo, la serialización posterior, el transporte HTTP y el renderizado. El tiempo varía con la máquina y su carga aunque el cromosoma se reproduzca.

## 10. Coste computacional: análisis del código

Sean `L` las plazas, `n` las personas, `A` las asignaciones nuevas e históricas consideradas, `P` la población y `G` las generaciones. Sea `C_eval` el coste de una evaluación completa.

La comprobación temporal contiene recorridos de parejas por profesional: su cota conservadora incluye `sum(A_e²)`, además de ordenaciones, acumulación de horas, preferencias y ausencias. Las salidas tempranas pueden reducir el trabajo real. `C_eval` también depende del historial y las listas de preferencias; no depende únicamente de `L`.

Una reparación calcula la evaluación base para cada plaza y puede probar hasta `n` candidatos por plaza. Una cota orientativa de llamadas es `L(n + 1)` evaluaciones completas. El coste de candidatos y ordenación se añade a esa cantidad.

El número de reparaciones es `P` para inicializar, más hasta `G(P - elitismo)` descendientes. Por tanto, un término dominante conservador es:

\[
O\big((P+G(P-elitismo))\,L(n+1)\,C_{eval}\big).
\]

La población requiere aproximadamente `O(PL)` espacio para cromosomas, además de evaluaciones y datos del problema. La evolución guarda un registro por generación, no todas las poblaciones.

Este análisis explica el posible cuello de botella de la evaluación repetida; no es un benchmark ni garantiza tiempos mensuales o anuales. Los máximos HTTP limitan entradas, pero no prueban que todas las instancias admitidas terminen en un plazo práctico.

## 11. Qué demuestra y qué no demuestra el algoritmo

El evaluador permite comprobar una propuesta respecto a las reglas presentes. La búsqueda devuelve la mejor encontrada en su recorrido y conserva su diagnóstico. No proporciona una cota del óptimo, una demostración de inviabilidad, una enumeración de soluciones ni una garantía de convergencia global con presupuesto finito.

Para valorar la aportación evolutiva hay que comparar contra la propia inicialización constructiva y repetir con varias semillas. Un resultado final factible no basta para atribuir la factibilidad a generaciones de cruce y mutación: la población inicial puede ser ya factible, como sucede en la ejecución documentada.
