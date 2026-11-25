"""Ejecutar desde la raíz: python -m app.backend --help."""
import argparse
from pathlib import Path

from . import ConfiguracionAG, algoritmo_genetico
from .io.serialization import cargar_problema, guardar_resultado


def main(argv: list[str] | None = None) -> int:
    """Lee los argumentos, exporta el cuadrante y devuelve el código de salida de la CLI."""
    defaults = ConfiguracionAG(semilla=42)
    parser = argparse.ArgumentParser(description="Planificador genético de enfermería de urgencias")
    parser.add_argument("--entrada", type=Path, default=Path(__file__).resolve().parents[2] / "examples" / "urgencias_semana.json")
    parser.add_argument("--salida", type=Path, default=Path("output/cuadrante.json"))
    parser.add_argument("--semilla", type=int, default=defaults.semilla)
    parser.add_argument("--poblacion", type=int, default=defaults.tam_poblacion)
    parser.add_argument("--generaciones", type=int, default=defaults.generaciones)
    parser.add_argument("--elitismo", type=int, default=defaults.elitismo)
    parser.add_argument("--torneo", type=int, default=defaults.tam_torneo)
    parser.add_argument("--mutacion", type=float, default=defaults.prob_mutacion)
    parser.add_argument("--cruce", type=float, default=defaults.prob_cruce)
    parser.add_argument("--paciencia", type=int, default=defaults.paciencia)
    parser.add_argument("--reparacion", choices=("adaptativa", "aleatoria", "mrv"), default=defaults.reparacion)
    args = parser.parse_args(argv)
    try:
        config = ConfiguracionAG(tam_poblacion=args.poblacion, generaciones=args.generaciones,
                                elitismo=args.elitismo, tam_torneo=args.torneo, prob_mutacion=args.mutacion,
                                prob_cruce=args.cruce, paciencia=args.paciencia, semilla=args.semilla,
                                reparacion=args.reparacion)
        problema = cargar_problema(args.entrada)
        if args.entrada.resolve() == args.salida.resolve():
            raise ValueError("La salida debe ser distinta de la entrada")
        resultado = algoritmo_genetico(problema, config)
        guardar_resultado(args.salida, resultado, problema)
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.error(str(error))
    print(f"Estado: {'factible' if resultado.evaluacion.factible else 'sin solución factible encontrada'}")
    print(f"Incumplimientos duros: {len(resultado.evaluacion.incumplimientos)}")
    print(f"Penalización blanda: {resultado.evaluacion.penalizacion_blanda:.3f}")
    print(f"Generaciones: {resultado.historial[-1].generacion}; tiempo: {resultado.duracion_segundos:.3f} s")
    print(f"Resultado: {args.salida.resolve()}")
    return 0 if resultado.evaluacion.factible else 1


if __name__ == "__main__":
    raise SystemExit(main())
