# Requisitos y decisiones de la primera fase

Este documento conserva el registro inicial de fuentes y decisiones. Actualizado
el 20 de septiembre de 2026 para reflejar la API y la interfaz ya implementadas.
La descripción técnica ampliada, las evidencias y la guía para la memoria están
en el [índice de documentación](README.md).

## Fuentes locales consultadas

- `documents/considerations/Descripción preliminar del proyecto.pdf`, páginas 1-2:
  enfermería de urgencias SAS; restricciones duras y blandas; cromosomas de
  calendario; operadores genéticos; Python y React; M/T/N, guardias 12/24 h y S/D.
- `documents/considerations/TFG.pdf`, página 1: herramienta de planificación
  basada en algoritmos genéticos e interfaz gráfica.
- `documents/references/manuals/Legislación sobre Régimen del Personal del Sistema
  Sanitario Público de Andalucía.pdf`, páginas PDF 235, 237 y 311: material sobre
  jornada, descansos y distintos ámbitos y períodos de cómputo. Es una recopilación
  histórica y contiene reglas relativas a colectivos diferentes. No se trasladan
  sus cifras automáticamente a contratos de enfermería actuales.
- `documents/references/manuals/Manual de vacaciones, permisos y licencias del
  personal.pdf`, páginas PDF 9-10, 28, 34 y 38: reducciones de jornada, permisos,
  efectos sobre noches previas y cómputos de jornada. En esta fase se modela la
  indisponibilidad autorizada; no se calcula el derecho ni el saldo de permisos.
- Los capítulos de propuesta, diseño y desarrollo de la memoria contienen texto
  de plantilla. Las decisiones de implementación se registran aquí para su
  incorporación posterior a la memoria.

## Trazabilidad

| Requisito de la propuesta | Implementación | Verificación |
| --- | --- | --- |
| Plantilla y jornada completa/parcial | Enfermero y Contrato | Equidad proporcional y límites de horas |
| M/T/N y G12/G24 | TipoTurno, Turno con inicio y duración | Solapamientos, noches y guardias |
| S/D | Estados derivados por fecha | Saliente tras noche y día libre posterior |
| Vacaciones y permisos | Ausencia con intervalo inclusivo | Noche previa que entra en ausencia |
| Cobertura mínima | Un gen por plaza | Varios profesionales distintos y huecos explícitos |
| Descansos 12/24 h configurables | Restricciones y evaluación de intervalos | Umbral exacto, inferior y turnos históricos |
| Noches consecutivas | Racha de fechas de inicio | Tres noches con máximo dos |
| Jornada semanal/mensual/anual | Límites individuales y tramos diarios | Cruce de semana/mes/año, acumulación histórica |
| Preferencias personales | Preferencia por día y tipo con peso | Preferencia de D no satisfecha por S |
| Equidad en horas/noches/festivos | Desviación absoluta media tras normalizar por jornada | Cargas relativas y pesos |
| Operadores genéticos | Torneo, cruce, mutación, reparación y elitismo | Reproducibilidad, padres intactos y mejor coste no creciente |
| Evaluación y tiempos | ResultadoAG y exportación JSON | CLI y estados factible/no encontrada |
| GUI React y exportación de datos | `main.jsx`, `api.js`, servidor HTTP y descargas JSON | Compilación verificada; pruebas HTTP; interacción de navegador pendiente de validación específica |

Se añade la posibilidad de exigir competencias por turno y de aportar historial
fijo para no reiniciar las restricciones en cada cambio de mes.

## Decisiones de modelado

- Los límites horarios son datos efectivos por persona. La jornada parcial
  normaliza la equidad, sin una segunda reducción de máximos ya ajustados.
- Las restricciones duras preceden siempre a las blandas; no se usa una suma
  ponderada que permita canjear descanso por satisfacción personal.
- Los huecos se conservan y se notifican. La falta de solución del algoritmo no
  constituye una prueba de inviabilidad del problema.
- Se cuenta cada infracción dura; no se interpreta su número como magnitud de
  daño ni como una certificación de cumplimiento normativo.
- El equilibrio de libranzas se aproxima por la equidad de carga y las
  preferencias de D. No se ha implementado todavía un objetivo específico para
  bloques de descanso o fines de semana completos.
- El turno N se considera nocturno; G12/G24 permiten indicar si cuentan como
  noche. El centro debe definirlo explícitamente para guardias.
- Los estados S/D se derivan del trabajo real. S incluye horas de continuidad de
  una guardia y no certifica descanso completo durante ese día.
- El historial se considera fijo y válido en su ámbito previo; se revisan los
  conflictos y acumulaciones que afectan a asignaciones nuevas.
- El backend utiliza la biblioteca estándar, sin dependencias externas de
  ejecución. La API local ya está implementada con `ThreadingHTTPServer`; el
  frontend utiliza React y Vite. Ambos reutilizan el mismo núcleo de dominio.

## Configuración de demostración, pendiente de validar con el centro

M 08:00-15:00, T 15:00-22:00 y N 22:00-08:00. Una plaza por turno.
Descanso general 12 h; después de N y G24, 24 h. Máximo dos noches consecutivas
y seis días con horas de trabajo consecutivos. Los contratos ficticios usan
40/160/1600 horas como topes semanales/mensuales/anuales para jornada completa,
y 20/80/800 para media jornada. Ninguna de estas cifras se presenta como el
perfil jurídico vigente del SAS. Los límites contractuales omitidos no se evalúan.

## Límites técnicos conocidos

La comprobación es completa respecto de las reglas implementadas y los datos
suministrados, pero faltan descanso semanal, excepciones y compensaciones, saldos
retribuidos de permisos, reglas de rotación adicionales y cómputos promedio.
Los horarios son locales sin ajuste de horario de verano. Es necesario aportar
historial suficiente para validar el inicio y los acumulados. El diagnóstico
inicial sobre la evaluación repetida se abordó con precalculados, caché y
reparación incremental. Los resultados y sus límites se recogen en el
[informe de rendimiento](../../studies/performance/INFORME_RENDIMIENTO.md).
