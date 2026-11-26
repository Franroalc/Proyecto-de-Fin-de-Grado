# 03. Modelo de dominio y formulación de restricciones

[Índice](README.md) · [Algoritmo](04_algoritmo_genetico.md)

Fuentes principales: [models.py](../../app/backend/domain/models.py) y [fitness.py](../../app/backend/domain/fitness.py).

## 1. Entidades y relaciones

```mermaid
classDiagram
    ProblemaPlanificacion "1" *-- "0..*" Enfermero
    ProblemaPlanificacion "1" *-- "0..*" Turno
    ProblemaPlanificacion "1" *-- "1" Restricciones
    ProblemaPlanificacion "1" *-- "0..*" AsignacionHistorica
    Enfermero "1" *-- "1" Contrato
    Enfermero "1" *-- "0..*" Ausencia
    Enfermero "1" *-- "0..*" Preferencia
    AsignacionHistorica --> Turno
    AsignacionHistorica --> Enfermero : enfermero_id
    class ProblemaPlanificacion {
        date inicio
        date fin
        tuple puestos
    }
    class Enfermero {
        str id
        str nombre
        frozenset competencias
    }
    class Turno {
        str id
        date fecha
        TipoTurno tipo
        time hora_inicio
        float duracion_horas
        int cobertura_minima
        datetime inicio
        datetime fin
    }
```

El historial vincula cada turno previo al ID del profesional. Las plazas y los candidatos estáticos se calculan al primer acceso, igual que los intervalos y tramos de cada turno. La [guía del algoritmo](04_algoritmo_genetico.md) describe cómo se reutilizan.

### Persona y contrato

`Enfermero` contiene identificador, nombre, contrato, ausencias, preferencias y competencias. La unicidad del identificador se comprueba al construir el problema. Los nombres pueden repetirse: no funcionan como claves.

`Contrato.fraccion_jornada` pertenece al intervalo `(0, 1]`. Los máximos semanales, mensuales y anuales son horas efectivas de esa persona. Un máximo `null` desactiva esa comprobación; un máximo cero la activa y no permite añadir horas en el período correspondiente. `max_turnos_periodo` cuenta asignaciones cuyo turno comienza en el horizonte.

Por ejemplo, una persona al 50 % con máximo semanal de 20 horas conserva ese máximo de 20; el evaluador no lo reduce a 10. La fracción de jornada se utiliza para comparar cargas relativas en las restricciones blandas.

### Turno y plaza

Un `Turno` tiene fecha de inicio, hora y duración. `M`, `T` y `N` son tipos semánticos: sus horarios concretos son datos de entrada. Las guardias `G12` y `G24` deben durar exactamente 12 y 24 horas. Toda duración debe ser mayor que cero y como máximo 24 horas.

`cobertura_minima` es un entero no negativo. Si vale 3, el turno genera tres plazas; si vale 0, no genera genes. Aunque el nombre del campo indica un mínimo, el algoritmo solo dispone de esas plazas y no crea sobrecobertura. En una solución factible se cubre exactamente la cantidad solicitada.

`competencias_requeridas` es un conjunto: deben estar todas presentes en las competencias del profesional. No hay niveles, caducidades ni sustitución entre competencias. `festivo` es un booleano explícito por turno; no se calcula desde el día de la semana. `es_noche` es verdadero para N o para cualquier turno con `cuenta_como_noche: true`.

### Ausencia y preferencia

Una ausencia abarca días completos, con inicio y fin inclusivos. Se transforma conceptualmente en el intervalo desde las 00:00 del primer día hasta las 00:00 del día siguiente al último. Una asignación está bloqueada si intersecta ese intervalo, aunque empiece la noche anterior.

Una preferencia indica fecha, tipo y peso no negativo. Expresa deseo de que ese tipo aparezca en el estado diario; no es una prohibición. Puede solicitar D o S, aunque estos valores no se admiten como turnos de cobertura. No se impide registrar preferencias contradictorias o repetidas: se evalúan por separado y sus penalizaciones pueden acumularse.

### Historial

`AsignacionHistorica` relaciona un profesional conocido con un turno que empieza antes del horizonte. Se rechaza repetir la pareja `(enfermero_id, turno.id)`. El historial es fijo y no genera genes.

Puede contener un turno que comience antes del primer día y finalice dentro de él. Se utiliza para descansos, rachas, horas acumuladas y estados diarios. Su cobertura no es una nueva demanda: se representa trabajo ya asignado. El modelo no comprueba exhaustivamente la coherencia de todas las entradas históricas entre sí.

## 2. Notación del problema

Sean `E` el conjunto de profesionales, `T` la lista de turnos y `c(t)` la cobertura solicitada. El número de genes es:

\[
L = \sum_{t\in T} c(t).
\]

La lista `puestos` repite cada turno `c(t)` veces respetando su orden en la entrada. Un cromosoma es:

\[
x=(x_1,\ldots,x_L),\qquad x_j\in E\cup\{\varnothing\}.
\]

`None` en Python y `null` en JSON representan una plaza sin cubrir. El espacio bruto tiene `(n + 1)^L` combinaciones para `n` profesionales. Esta expresión describe la representación sin filtrar restricciones; no es una medición del número de soluciones factibles.

Ejemplo: con dos plazas M y una N, `("ENF-10", "ENF-20", null)` asigna dos personas a M y deja N vacante. Repetir `ENF-10` en las dos plazas del mismo M genera un solapamiento: la persona no puede cubrir ambas a la vez.

## 3. Semántica temporal

Cada turno se interpreta como un intervalo semiabierto `[inicio, fin)`. Acabar a las 00:00 no significa trabajar el día que empieza en ese instante. Del mismo modo, un turno que termina exactamente al inicio de una ausencia no la intersecta.

`Turno.tramos` divide el intervalo por medianoches. `tramos_diarios` expone esos tramos al evaluador. Una noche de 22:00 a 08:00 aporta dos horas al día inicial y ocho al siguiente. Cada tramo se acumula en la semana ISO `(año ISO, semana ISO)`, mes natural `(año, mes)` y año natural correspondiente. El año ISO de una semana no siempre coincide con el año natural del día; la implementación utiliza `isocalendar()[:2]` para evitar confundirlos.

El horizonte limita la fecha de comienzo de los turnos nuevos. Un turno del último día puede finalizar fuera del horizonte y se computa completo, también para horas y días trabajados. El calendario exportado solo tiene columnas para las fechas del horizonte.

Los tiempos son civiles locales y no llevan zona horaria. La suma de duración no contempla cambios de horario de verano. Esta es una limitación del modelo actual, especialmente relevante al planificar noches de cambio de hora.

## 4. Restricciones duras

`calcular_fitness` devuelve una colección de `Incumplimiento`, con `codigo`, `detalle` y, cuando corresponde, `enfermero_id` y `turno_id`. Los errores de estructura del cromosoma —longitud o ID desconocido— lanzan `ValueError`; no se contabilizan como infracciones de una propuesta.

| Código | Condición detectada | Unidad de contabilización |
| --- | --- | --- |
| `cobertura` | Gen sin profesional | Una por plaza vacante |
| `ausencia` | Intersección con alguna ausencia de la persona | Una por asignación afectada |
| `competencias` | El conjunto requerido no es subconjunto del disponible | Una por asignación, no por competencia que falta |
| `solapamiento` | Un turno posterior empieza antes de acabar otro de la persona | Una por pareja conflictiva examinada |
| `descanso` | Intervalos sin solaparse pero separados menos de lo exigido | Una por pareja conflictiva examinada |
| `horas_semana` | Horas de una semana ISO superiores al máximo | Una por persona y período afectado por turnos nuevos |
| `horas_mes` | Horas del mes natural superiores al máximo | Una por persona y período afectado por turnos nuevos |
| `horas_ano` | Horas del año natural superiores al máximo | Una por persona y período afectado por turnos nuevos |
| `max_turnos` | Asignaciones nuevas por encima del máximo del horizonte | Una por persona |
| `dias_consecutivos` | Racha de días con horas superior al máximo | Una por día excedido que tiene trabajo de turnos nuevos |
| `noches_consecutivas` | Racha de fechas de inicio nocturno superior al máximo | Una por fecha excedida con noche nueva |

El número de infracciones no cuantifica su gravedad. Superar un límite horario por una hora y por diez horas puede producir el mismo número de registros. El diagnóstico incluye la cantidad, pero la clave de ordenación usa el recuento.

### Descanso entre intervalos

Los turnos históricos y nuevos de cada persona se ordenan por `(inicio, id)`. Para un turno anterior `a`, el descanso requerido es:

\[
r(a)=\max\{r_{general},\;r_{noche}\,\mathbf{1}_{a.es\_noche},\;
r_{G24}\,\mathbf{1}_{a.tipo=G24}\}.
\]

Si el siguiente turno empieza antes del final de `a`, hay solapamiento. Si empieza entre su final y `final + r(a)`, hay falta de descanso. La igualdad con el instante mínimo admitido es válida. No se emiten ambos códigos para la misma pareja.

Se consideran parejas más allá de turnos adyacentes para detectar, por ejemplo, dos turnos contenidos en una guardia larga. Para un mismo turno anterior se puede terminar el recorrido cuando un siguiente inicio ya satisface el descanso; los restantes empiezan más tarde. Los conflictos exclusivamente históricos se omiten.

### Horas y rachas con historial

Las horas incluyen los turnos históricos suministrados. Solo se emiten excesos para períodos en los que aparece trabajo de un turno nuevo. Si un contrato tiene límite anual, aportar únicamente la semana anterior no permite conocer todo el acumulado anual. No existe un saldo horario resumido independiente del historial de turnos.

Los días consecutivos se calculan sobre el conjunto de fechas con cualquier cantidad positiva de trabajo. Una noche suele aportar dos días. Las noches consecutivas se calculan por fecha de comienzo; varias asignaciones en una misma fecha no añaden fechas extra a la racha. Una racha de cinco fechas con máximo dos puede aportar tres incumplimientos, si esas fechas excedidas corresponden a nuevas asignaciones.

## 5. Estados del calendario

`estado_dia(turnos, fecha)` aplica este orden:

1. Si comienzan turnos ese día, devuelve sus tipos en una lista.
2. Si no comienza ninguno y un turno anterior cruza estrictamente la medianoche inicial, devuelve `["S"]`.
3. En otro caso devuelve `["D"]`.

S y D son estados derivados del trabajo. Un nuevo comienzo tiene prioridad sobre la continuidad de un turno previo. Al evaluar preferencias se usan los turnos nuevos y el historial. El calendario exportado se construye solo con los turnos nuevos, por lo que un saliente exclusivamente histórico no aparece en esa vista. Las ausencias se consultan en la entrada.

## 6. Restricciones blandas y función objetivo

Sea `H(x)` el número de incumplimientos duros. Una solución es factible si y solo si `H(x) = 0` según este evaluador y estos datos.

Para cada preferencia `p`, se suma su peso cuando el tipo solicitado no está presente en el estado de su fecha. Se ignoran las preferencias fuera del horizonte. El coste bruto es:

\[
P(x)=\sum_{e\in E}\sum_{p\in P_e}\omega_p\,
\mathbf{1}_{p.fecha\in horizonte\;\land\;p.tipo\notin estado(e,p.fecha)}.
\]

Para cada persona se calculan las horas completas de sus turnos nuevos, número de turnos nocturnos y número de turnos marcados como festivos. Cada magnitud se divide por su fracción de jornada `f_e`:

\[
q_e^{horas}=horas_e/f_e,\qquad
q_e^{noches}=noches_e/f_e,\qquad
q_e^{festivos}=festivos_e/f_e.
\]

La dispersión de una métrica es su desviación absoluta media respecto de la media de toda la plantilla:

\[
\bar q=\frac{1}{n}\sum_e q_e,\qquad
D(q)=\frac{1}{n}\sum_e |q_e-\bar q|.
\]

Con plantilla vacía se devuelve cero para esta dispersión. Se incluye en la media a personas sin asignaciones, aunque estén ausentes durante todo el horizonte. No se pondera por disponibilidad ni se resta el historial para equilibrar cargas previas.

El coste blando es:

\[
B(x)=w_pP(x)+w_hD(q^{horas})+w_nD(q^{noches})+w_fD(q^{festivos}).
\]

`desglose_blandas` almacena los cuatro términos ya multiplicados por sus pesos. Por ejemplo, una preferencia incumplida de peso 3 con `peso_preferencias = 3` aporta 9, no 3. Un componente con peso cero queda desactivado.

Finalmente se minimiza lexicográficamente:

\[
F(x)=(H(x),B(x)).
\]

Una clave `(0, 10000)` precede a `(1, 0)`. Entre propuestas con el mismo número de incumplimientos decide el coste blando. No se utilizan pesos para canjear restricciones duras por satisfacción individual.

### Ejemplo de equidad proporcional

Si A trabaja al 100 % y B al 50 %, asignar 14 horas a A y 7 a B produce cargas normalizadas `(14, 14)` y dispersión cero. Asignar 14 horas a ambos produce `(14, 28)`, media 21 y dispersión 7. Así se favorece un reparto proporcional a la jornada, aunque la combinación discreta de turnos puede impedir alcanzar dispersión cero.

## 7. Valores por defecto frente al ejemplo

| Parámetro | `Restricciones()` | Instancia semanal |
| --- | --- | --- |
| Descanso general | 12 h | 12 h |
| Descanso tras noche | 12 h | 24 h |
| Descanso tras G24 | 24 h | 24 h |
| Máximo de noches consecutivas | 2 | 2 |
| Máximo de días con trabajo consecutivos | 6 | 6 |
| Peso de preferencias | 1 | 3 |
| Peso de equidad de horas | 1 | 1 |
| Peso de equidad de noches | 1 | 2 |
| Peso de equidad de festivos | 1 | 2 |

Con 24 horas de descanso tras una noche de 22:00 a 08:00, la misma persona no puede comenzar otra noche a las 22:00 de ese día: solo han pasado 14 horas. El límite de dos noches consecutivas no anula la regla de descanso; ambas se aplican simultáneamente. Estos valores son de demostración y deben justificarse por separado de cualquier afirmación normativa.
