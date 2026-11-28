"""Command line entry point: `python -m cafenorte`."""

import argparse
import sys
from datetime import date
from pathlib import Path

from cafenorte.pipeline import DataQualityError, run_pipeline
from cafenorte.report import render_console

REPO_ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m cafenorte",
        description="Construye el modelo analítico de CaféNorte y responde las 4 preguntas de negocio.",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=REPO_ROOT / "data" / "raw",
        help="carpeta con los 4 archivos fuente o con datos_cafenorte.zip (default: data/raw)",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=REPO_ROOT / "warehouse" / "cafenorte.duckdb",
        help="archivo DuckDB donde se persiste el modelo (default: warehouse/cafenorte.duckdb)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=REPO_ROOT / "output",
        help="carpeta para las respuestas en CSV y Markdown (default: output)",
    )
    parser.add_argument(
        "--as-of",
        type=date.fromisoformat,
        help="fecha de corte AAAA-MM-DD (default: último día con datos en POS, ERP y Shopify)",
    )
    args = parser.parse_args(argv)

    try:
        result = run_pipeline(args.data_dir, args.db, args.output_dir, args.as_of)
    except (DataQualityError, FileNotFoundError) as error:
        print(f"El pipeline se detuvo: {error}", file=sys.stderr)
        return 1

    print(render_console(result))
    print(f"\nModelo persistido en {args.db}")
    print(f"Respuestas en {args.output_dir / 'respuestas.md'} y CSV por vista")
    return 0


if __name__ == "__main__":
    sys.exit(main())
