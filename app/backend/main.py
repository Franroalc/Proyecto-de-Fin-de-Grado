"""Ejecutar desde la raíz: python -m app.backend --help."""
import argparse
from pathlib import Path
from .genetic_algorithm import ConfiguracionAG, algoritmo_genetico
from .serialization import cargar_problema, guardar_resultado


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Planificador genético de enfermería de urgencias")
    parser.add_argument("--entrada", type=Path, default=Path(__file__).resolve().parents[2] / "examples" / "urgencias_semana.json")
    parser.add_argument("--salida", type=Path, default=Path("output/cuadrante.json"))
    parser.add_argument("--semilla", type=int, default=42)
    parser.add_argument("--poblacion", type=int, default=30)
    parser.add_argument("--generaciones", type=int, default=50)
    parser.add_argument("--elitismo", type=int, default=2)
    parser.add_argument("--torneo", type=int, default=3)
    parser.add_argument("--mutacion", type=float, default=0.08)
    parser.add_argument("--cruce", type=float, default=0.85)
    parser.add_argument("--paciencia", type=int, default=15)
    args = parser.parse_args(argv)
    try:
        config = ConfiguracionAG(tam_poblacion=args.poblacion, generaciones=args.generaciones,
                                elitismo=args.elitismo, tam_torneo=args.torneo, prob_mutacion=args.mutacion,
                                prob_cruce=args.cruce, paciencia=args.paciencia, semilla=args.semilla)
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
