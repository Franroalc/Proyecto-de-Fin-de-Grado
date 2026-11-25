# 07. Pruebas, resultados observados y evaluación experimental

[Índice](README.md) · [Instalación](08_instalacion_y_mantenimiento.md)

El 20 de noviembre de 2026 se superaron 34 pruebas con `python -m unittest discover -s tests -q`. La nueva prueba HTTP comprueba cancelación, límite de tiempo y reutilización del motor. El inventario de 33 pruebas y la evidencia de septiembre se conservan como registro histórico.

El 25 de noviembre de 2026, tras reorganizar los módulos, se superaron 35 pruebas de Python y cuatro de Chromium. La corrida de la CLI con semilla 42 conservó las 21 asignaciones, los cero incumplimientos duros, el coste blando 2,6875 y las 24 generaciones de la línea base. El JSON completo coincidió salvo en la duración.

Las 60 ejecuciones de calidad y los seis casos de escala reprodujeron todos los campos de los CSV históricos salvo el tiempo. El piloto S y el perfil de CPU para S completaron la ejecución y reprodujeron el fitness registrado.

Las comparaciones de calidad y las mediciones de escala se describen en [los estudios de calidad](../../studies/quality/README.md). El estudio de tiempo y memoria está en el [informe de rendimiento](../../studies/performance/INFORME_RENDIMIENTO.md). Las pruebas de navegador y el protocolo con participantes se recogen en la [validación de la interfaz](10_validacion_interfaz.md).

## 1. Niveles de verificación

El proyecto utiliza `unittest` de la biblioteca estándar. [test_planificador.py](../../tests/test_planificador.py) combina pruebas de reglas, validaciones, operadores y CLI; [test_api.py](../../tests/test_api.py) utiliza un servidor HTTP real en un puerto efímero de loopback.

Las pruebas de API arrancan `ThreadingHTTPServer` en un hilo, envían peticiones con `HTTPConnection` y cierran el servidor al terminar. La prueba de CLI utiliza un directorio temporal. La batería comprueba comportamientos concretos mediante aserciones; el número de pruebas no equivale a cobertura de líneas, ramas o requisitos completa.

## 2. Inventario histórico de 33 pruebas

Los nombres se conservan tal como aparecen en el código para facilitar su localización. Algunas pruebas contienen varios escenarios o subcasos.

### RestriccionesTests: 16 métodos

| Método | Comportamiento comprobado |
| --- | --- |
| `test_ids_reales_y_cobertura_multiple` | IDs de texto, dos profesionales distintos, duplicación simultánea y vacante |
| `test_ausencia_bloquea_noche_previa` | Noche que entra en ausencia; final exacto antes de ausencia |
| `test_competencias` | Detección de competencias insuficientes |
| `test_descanso_exacto_y_insuficiente` | Igualdad válida con el mínimo y comienzo demasiado temprano |
| `test_descanso_tras_noche_y_guardia` | Descansos especiales después de N y G24 |
| `test_solapamiento_contenido_en_guardia` | Detección de varios intervalos contenidos en una guardia |
| `test_limites_horas_y_turnos` | Excesos semanales, mensuales, anuales y de número de turnos |
| `test_division_noche_en_ano_nuevo` | Reparto de horas entre dos años y meses |
| `test_division_noche_en_semana_nueva` | Reparto de noche dominical entre semanas ISO |
| `test_noches_consecutivas` | Exceso de tres noches respecto al máximo dos |
| `test_dias_consecutivos_y_descanso_intermedio` | Exceso de siete días y ruptura de racha por día libre |
| `test_historial_descansos_y_rachas` | Efecto del trabajo previo sobre el primer día |
| `test_historial_acumula_horas_del_mes` | Acumulación de horas históricas en un máximo mensual |
| `test_preferencia_descanso_y_saliente` | Estados S/D y preferencia D incumplida por un saliente |
| `test_equidad_proporcional_y_preferencias_no_superan_duras` | Equilibrio según jornada y prioridad dura frente a peso blando elevado |
| `test_equidad_noches_y_festivos` | Dispersión de una noche festiva entre dos personas |

### ValidacionTests: 6 métodos

| Método | Comportamiento comprobado |
| --- | --- |
| `test_ids_duplicados_y_cromosomas_invalidos` | IDs repetidos, longitud incorrecta e identificadores desconocidos |
| `test_valores_invalidos` | Duraciones, coberturas, fracciones, ausencia invertida y turno fuera de horizonte |
| `test_configuracion_ag_invalida` | Población, generaciones, elitismo, probabilidades, torneo y semilla inválidos |
| `test_guardias_y_tipos_invalidos` | Duraciones de guardias, enum de turno y booleano festivo |
| `test_competencias_json_deben_ser_lista` | Rechazo de una cadena en lugar de lista de competencias |
| `test_campos_desconocidos_no_se_ignoran` | Rechazo de una clave raíz mal escrita |

### AlgoritmoTests: 6 métodos

| Método | Comportamiento comprobado |
| --- | --- |
| `test_cero_y_un_gen_y_poblacion_pequena` | Problemas vacíos, un gen, cero generaciones y cruce degenerado |
| `test_instancia_imposible_se_reporta` | Vacantes con demanda excesiva o plantilla vacía y estado no factible |
| `test_reparacion_no_inventa_cobertura` | Sustitución de profesional duplicado por dos personas distintas |
| `test_operadores_no_modifican_padres` | Progenitor intacto, longitud de mutación y torneo mayor que población |
| `test_reproducibilidad_y_elitismo` | Igual cromosoma/evolución con semilla fija, factibilidad y mejor clave no creciente |
| `test_cli_exporta_y_codigos_de_salida` | Exportación, 21 asignaciones, 8 personas y códigos 0/1 |

El nombre «instancia imposible» corresponde a casos artificiales de la prueba. El producto mantiene la denominación prudente «sin solución factible encontrada» para resultados generales.

### ApiTests: 5 métodos

| Método | Comportamiento comprobado |
| --- | --- |
| `test_health_and_unknown` | Salud 200 y endpoint inexistente 404 |
| `test_validate_and_plan` | Validación 200 y estructura del resultado de planificación |
| `test_infeasible_is_a_result` | Demanda con plantilla vacía devuelve 200 y `factible: false` |
| `test_invalid_shapes_and_configuration` | Formas inválidas, generaciones por encima del máximo y contenido incorrecto |
| `test_busy_and_traversal` | Bloqueo ocupado 409 e intento de escapar del directorio estático 404 |

La última prueba mantiene el bloqueo de forma controlada; no es una prueba de carga con varios cálculos completos simultáneos.

## 3. Verificación realizada el 20 de septiembre de 2026

| Comprobación | Entorno o comando | Resultado observado |
| --- | --- | --- |
| Intérprete | Python 3.14.7 de 64 bits, Windows 11 | Compatible con la ejecución realizada |
| Suite | `python -m unittest discover -s tests -v` | 33 pruebas, OK, 1,115 s en la ejecución satisfactoria |
| Herramientas frontend | Node v24.21.0, npm 11.19.0 | Disponibles en el equipo |
| Compilación | `npm run build` desde `app/frontend` | Vite 6.4.3, 24 módulos, éxito; 834 ms indicados por Vite |
| Ejecución de referencia | CLI, semilla 42 y parámetros por defecto | Factible, cero incumplimientos |

El primer intento de pruebas dentro del entorno aislado falló por permisos al crear el archivo temporal de la prueba CLI. El primer intento de compilación falló con `spawn EPERM` al lanzar el subproceso de esbuild. Ambas operaciones se repitieron fuera de ese aislamiento y terminaron correctamente. No se modificó el código para hacerlas pasar.

La compilación comprueba que se pueden transformar y empaquetar los módulos del frontend. No verifica que todas las interacciones funcionen en un navegador ni constituye una evaluación visual. Tampoco se ha medido cobertura automatizada de código en esta revisión.

## 4. Ejecución reproducible de demostración

Desde la raíz del repositorio:

```powershell
python -m app.backend --semilla 42 --salida output/documentacion/cuadrante_semilla42.json
```

Se utilizó [urgencias_semana.json](../../examples/urgencias_semana.json): ocho profesionales, uno al 50 %, siete días, 21 plazas, 168 horas de turnos nuevos, una ausencia de dos días y una preferencia de descanso. La noche final termina el 21 de septiembre, fuera de las columnas del horizonte, y su duración se computa completa.

La configuración efectiva fue población 30, máximo 50 generaciones, elitismo 2, torneo 3, cruce 0,85, mutación 0,08, paciencia 15 y semilla 42.

| Métrica | Valor observado |
| --- | --- |
| Estado | `factible` |
| Incumplimientos duros | 0 |
| Coste blando inicial, generación 0 | 3,4375 |
| Coste blando final | 2,6875 |
| Preferencias, término ponderado | 0 |
| Equidad de horas, término ponderado | 2,1875 |
| Equidad de noches, término ponderado | 0,5 |
| Equidad de festivos, término ponderado | 0 |
| Última generación evaluada | 24 |
| Registros de evolución | 25 |
| Duración interna del algoritmo | 5,743035099992994 s |

El coste mejora en la generación 4 a 3,3125 y en la 9 a 2,6875. Se mantiene hasta la 24. Dado que el máximo era 50 y el coste final no era cero, se infiere que terminó al acumular 15 generaciones sin mejora. La salida no exporta un campo de motivo de parada.

En esta ejecución, la mejora blanda respecto al mejor individuo inicial fue 0,75, aproximadamente un 21,82 %. La población inicial ya contenía una propuesta factible: este caso evidencia una mejora de coste durante la evolución, no que el cruce fuese necesario para alcanzar factibilidad.

La ausencia de penalización de festivos se explica porque todos los turnos del ejemplo tienen `festivo: false`. No demuestra un reparto satisfactorio cuando sí hay festivos. El coste de preferencias cero indica satisfacción de la preferencia modelada en este caso, no de preferencias que no se hayan introducido.

El resultado íntegro se conserva en [evidencias/cuadrante_semilla42.json](evidencias/cuadrante_semilla42.json), y el entorno, los comandos y las huellas de archivos en [evidencias/verificacion.json](evidencias/verificacion.json). La copia documental permite conservar la evidencia aunque `output` esté excluido de Git.

## 5. Interpretación y amenazas a la validez

**Validez funcional:** los casos automatizados respaldan comportamientos específicos. No comprueban todas las combinaciones de reglas ni todos los JSON malformados. La propia evaluación sirve también para reparar; un defecto del evaluador podría afectar a ambos mecanismos. Casos con resultados esperados calculados manualmente ayudan a reducir esa dependencia.

**Validez experimental:** una instancia y una semilla no permiten estimar la variabilidad del algoritmo. Los pesos tienen unidades diferentes y condicionan el coste agregado. Comparar costes de instancias de distinto tamaño o con otros pesos requiere interpretar sus componentes.

**Validez externa:** la plantilla es ficticia, el historial está vacío y la escala es semanal. No se puede extrapolar el tiempo a un hospital o un horizonte anual. No hay evaluación de profesionales sanitarios documentada.

**Reproducibilidad:** se necesita la entrada original, configuración, orden de datos y versión del código. La duración no es determinista. La revisión incluye archivos previamente sin confirmar en Git, por lo que se conservan huellas para identificar lo observado.

## 6. Protocolo para ampliar la evaluación experimental

Este apartado es un plan de trabajo, no un conjunto de experimentos ya ejecutados.

### Preguntas evaluables

1. ¿Con qué frecuencia se obtiene cobertura completa en cada familia de instancias?
2. ¿Cuánto mejora el coste respecto de la inicialización constructiva?
3. ¿Qué relación hay entre presupuesto computacional, variabilidad y calidad?
4. ¿Cómo influyen la jornada parcial, ausencias, historial y escasez de competencias?

### Diseño de instancias

Preparar casos sintéticos con varios horizontes y tamaños de plantilla, manteniendo identificadas las reglas activas. Incluir casos con solución conocida construida de antemano, casos con demanda superior a recursos y casos cercanos al límite. Añadir escenarios con festivos, guardias, cruces de mes/año y distintas disponibilidades.

Cada instancia debe tener ID, descripción, archivo de entrada y criterio que justifique su propósito. Un caso «difícil» no debe etiquetarse como imposible solo porque el algoritmo no lo resolvió.

### Comparaciones

Usar como base `generaciones = 0` con la misma población y semilla: mide el mejor de las construcciones iniciales. Compararlo con el algoritmo completo permite separar la aportación de la evolución. Para una comparación de eficiencia, contabilizar también el tiempo o las evaluaciones: el algoritmo completo consume más trabajo que esa base.

Una segunda base posible sería una construcción única, ejecutada mediante la API Python. La configuración pública exige al menos dos individuos, por lo que no debe simularse una población de uno en la CLI. Comparar con un método exacto exigiría implementarlo por separado y verificar que utiliza exactamente las mismas reglas.

### Semillas y métricas

Fijar antes del experimento una lista de semillas —por ejemplo, 0 a 29— y repetir cada configuración con esa lista. Ese número es una propuesta de diseño, no una obligación estadística. Conservar también las ejecuciones fallidas, sin seleccionar únicamente las mejores.

Registrar por ejecución: instancia, semilla, configuración, factibilidad, vacantes, incumplimientos por tipo, coste total y por componente, coste inicial, generaciones, tiempo y versión del código. Resumir tasa de factibilidad, mediana y dispersión de tiempo y coste. Analizar coste blando entre resultados factibles de forma separada de los resultados incompletos.

### Sensibilidad de parámetros

Variar población, mutación, torneo, elitismo y paciencia de forma controlada. Mantener constantes las instancias y semillas. Cambiar un parámetro cada vez facilita interpretar tendencias; las interacciones requieren un diseño adicional. No se deben presentar los valores por defecto como «óptimos» sin este estudio.

## 7. Comprobaciones pendientes

| Área | Comprobación propuesta | Razón |
| --- | --- | --- |
| HTTP | Límites exactos de tamaño y horizonte; respuesta 500 y liberación del bloqueo | Cubrir fronteras no comprobadas por la suite actual |
| Modelo | Historial complejo, preferencias repetidas y ausencias largas | Ampliar interacciones entre reglas |
| Reparación | Casos factibles donde una decisión voraz deja vacantes | Caracterizar la limitación de no usar retroceso |
| Frontend | Importar, editar, descartar, exportar y recuperar de errores | No hay pruebas automatizadas de navegador |
| Accesibilidad | Teclado, lector de pantalla y contraste | Verificar las medidas presentes en CSS/JSX |
| Rendimiento | Instancias mensuales con historial creciente | Medir el coste de reevaluación completa |
| Dominio | Revisión de políticas y resultados con el centro | Validar que el modelo representa necesidades reales |

## 8. Verificación en navegador

El [protocolo de interfaz](10_validacion_interfaz.md) indica cómo ejecutar Playwright y cómo organizar una sesión moderada con participantes.
