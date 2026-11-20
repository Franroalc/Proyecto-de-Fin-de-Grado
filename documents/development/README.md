# Documentación técnica para la memoria del TFG

Esta colección describe la implementación del planificador de enfermería de urgencias que existe en el repositorio. Está pensada como base para los capítulos de análisis, diseño, desarrollo y evaluación de la memoria. Incluye decisiones, fórmulas, diagramas, ejemplos y referencias al código para poder justificar cada afirmación técnica.

**Fecha de revisión: 20 de septiembre de 2026.** La descripción procede de la lectura del código y de las verificaciones indicadas en el capítulo de pruebas. Los razonamientos sobre alternativas y complejidad se identifican como análisis del diseño; no reconstruyen una cronología de desarrollo que no está documentada.

## Itinerario de lectura

| Documento | Contenido | Uso en la memoria |
| --- | --- | --- |
| [01. Alcance y requisitos](01_alcance_y_requisitos.md) | Problema, actores, casos de uso y trazabilidad | Introducción y propuesta |
| [02. Arquitectura y decisiones](02_arquitectura_y_decisiones.md) | Capas, dependencias, secuencias y alternativas | Diseño y justificación tecnológica |
| [03. Modelo y restricciones](03_modelo_y_restricciones.md) | Entidades, intervalos, historial y función objetivo | Modelado y formulación |
| [04. Algoritmo genético](04_algoritmo_genetico.md) | Representación, operadores, reparación, parada y coste | Desarrollo del optimizador |
| [05. Datos, API y CLI](05_datos_api_y_cli.md) | Diccionario JSON, HTTP, errores e integración | Desarrollo y anexos técnicos |
| [06. Interfaz y manual de uso](06_interfaz_y_manual.md) | Estado React, pantallas y recorrido de usuario | Interfaz y manual de usuario |
| [07. Pruebas y evaluación](07_pruebas_y_evaluacion.md) | Verificación actual, resultados observados y protocolo experimental | Validación y discusión |
| [08. Instalación y mantenimiento](08_instalacion_y_mantenimiento.md) | Arranque, diagnóstico y ampliaciones del código | Manual técnico y trabajo futuro |
| [09. Guía de redacción](09_guia_para_la_memoria.md) | Correspondencia con LaTeX, textos de partida y evidencias pendientes | Preparación de la memoria |
| [Requisitos y decisiones de la primera fase](requisitos_y_decisiones.md) | Registro previo de fuentes y decisiones | Antecedentes del diseño |

Los enlaces a módulos apuntan al código fuente; los nombres de clases, funciones y pruebas permiten localizar la implementación aunque cambien los números de línea. Los diagramas están escritos en Mermaid y pueden visualizarse en un lector compatible. Para incorporarlos a LaTeX habrá que exportarlos a un formato gráfico admitido por el documento.

## Qué se puede afirmar con esta documentación

El sistema implementa una búsqueda genética con reparación constructiva, evaluación explicable y prioridad lexicográfica de restricciones duras. Permite usar el mismo núcleo desde Python, una CLI y una aplicación React con API HTTP local. La instancia ficticia incluida se ha ejecutado y la batería existente se ha verificado.

La factibilidad se limita a las reglas implementadas y a los datos suministrados. No acredita el cumplimiento completo de la normativa SAS ni la idoneidad clínica de un cuadrante. No hay una validación con un centro asistencial registrada en esta revisión. Tampoco hay un estudio comparativo que permita afirmar superioridad frente a otros algoritmos.

## Evidencias conservadas

- [Resultado íntegro de la demostración](evidencias/cuadrante_semilla42.json).
- [Identificación del entorno y de los archivos revisados](evidencias/verificacion.json).
- La relación de pruebas, el resultado de su ejecución y sus límites están en [Pruebas y evaluación](07_pruebas_y_evaluacion.md).

El repositorio tenía cambios previos sin confirmar cuando se elaboró la documentación. Por ello, el último commit por sí solo no identifica la implementación analizada. El manifiesto de evidencias registra las huellas SHA-256 del código, pruebas, configuración e instancia utilizados. Antes de entregar la memoria conviene guardar una revisión Git que incluya todos los archivos correspondientes.

## Convenciones

**Implementado** significa que el comportamiento se encuentra en el código actual. **Verificado** significa que se ha ejecutado la comprobación descrita. **Propuesto** identifica una ampliación o un experimento aún no realizado. Las cifras de una ejecución concreta se presentan como observaciones, no como garantías de rendimiento.

La memoria original se mantiene en [documents/memory](../memory). Esta colección complementa esa plantilla; no sustituye la revisión bibliográfica, las decisiones del tutor ni la redacción personal de las conclusiones.
