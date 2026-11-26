# 09. Memoria del TFG

La fuente principal está en [`documents/memory/main.tex`](../memory/main.tex).
El [diseño](../memory/chapters/C4-disenno.tex) explica el modelo, el
[desarrollo](../memory/chapters/C5-desarrollo.tex) describe la evolución del
motor y el [capítulo de pruebas](../memory/chapters/C6-pruebas.tex) reúne la
comparación S/M/L. El [anexo de contratos y reproducción](../memory/chapters/A2-anexo.tex)
contiene los comandos de verificación.

Para compilar desde la raíz del repositorio con una distribución LaTeX y
`latexmk`, elige un directorio de salida independiente.

```powershell
Set-Location documents/memory
latexmk -pdf -interaction=nonstopmode -halt-on-error '-outdir=../../output/memoria' main.tex
```

Para citar una medición, indica escenario, revisión del algoritmo, semillas,
presupuesto y reloj utilizado. Los [resultados por fases](../../studies/performance/INFORME_RENDIMIENTO.md)
distinguen optimización del tiempo y cambios de cobertura o coste blando.
Los [CSV de calidad](../../studies/quality/results/) y la
[demostración semanal conservada](evidencias/cuadrante_semilla42.json)
pertenecen a series distintas.

La memoria conserva la bibliografía en
[`chapters/bibliografia.bib`](../memory/chapters/bibliografia.bib).
El [enunciado y la propuesta preliminar](../considerations/) documentan el
alcance original.
