# Evaluación semanal comparada

Desde la raíz, ejecutar `python -m experimentos.evaluar`. El programa emite un CSV con las mediciones individuales. Las semillas 42 a 46 se reutilizan en los dos métodos. La población de 10 y las 10 generaciones con dos élites producen 90 construcciones por ejecución en esta serie. Este presupuesto es menor que el del estudio semanal de la memoria. Los tiempos dependen del equipo.

El escenario base usa el ejemplo original. El segundo requiere dos profesionales con competencia de triaje cada mañana y marca el domingo como festivo. El tercero conserva esa demanda con solo tres profesionales.

La construcción repetida mejora el coste del genético en las cinco comparaciones del ejemplo base. En triaje ambos cubren todas las plazas, con tres victorias para la construcción, una para el genético y un empate. Con plantilla insuficiente el genético obtiene 12 incumplimientos en las cinco semillas y la construcción obtiene 12 en cuatro y 13 en una. Los resultados se comparan primero por incumplimientos y después por coste blando. La evidencia se limita a estas variantes semanales y este presupuesto.

Las nueve instancias se conservan en [json/](json/) y se pueden abrir con «Importar JSON» en Turnia o pasar a la CLI con `--entrada`. Los parámetros de cada serie se configuran al ejecutar la medición.

## Escala con demanda diaria constante

Ejecutar `python -m experimentos.medir_escala` desde la raíz. Se cruzan 7, 30 y 365 días con 8 y 32 profesionales. Cada horizonte solicita tres plazas al día. Aumentar la plantilla mantiene fija la demanda y cambia la disponibilidad por plaza. Las mañanas de cada séptimo día se sustituyen por guardias de 12 horas con competencia de triaje. Hay festivos sintéticos e historial de una noche previa.

Esta medición usa semilla 42, población de tres individuos, una generación y una élite. Los tiempos incluyen el arranque del proceso y excluyen la preparación de los datos. Son observaciones individuales con presupuesto pequeño. El coste blando depende de la plantilla y del horizonte.

En la primera serie (`escala.csv`) ambos casos anuales agotaron el límite de 20 segundos. La segunda serie (`escala_completa.csv`) utiliza un límite de 300 segundos. Una fila con estado «limite» solo registra la interrupción del cálculo.

Un perfil independiente con cProfile sobre 30 días y 32 personas registró 916 llamadas a calcular_fitness con 1,36 segundos acumulados de 1,40 segundos del algoritmo. Las cinco llamadas a reparar acumularon 1,39 segundos e incluyen las evaluaciones que realizan internamente. Las mediciones del CSV se realizaron sin instrumentar el algoritmo.
