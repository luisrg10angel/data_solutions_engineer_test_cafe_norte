"""Build the CaféNorte analytical model end to end and publish the answers."""

from datetime import date
from pathlib import Path

import duckdb

from cafenorte import report
from cafenorte.ingest import ensure_source_files, load_raw
from cafenorte.quality import run_blocking_checks

SQL_DIR = Path(__file__).parent / "sql"


class DataQualityError(RuntimeError):
    """A blocking check failed: stopping is safer than publishing numbers built on bad data."""


def run_sql_layer(con: duckdb.DuckDBPyConnection, schema: str) -> None:
    """Run every script in sql/<schema>/ in file-name order."""
    con.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
    for script in sorted((SQL_DIR / schema).glob("*.sql")):
        con.execute(script.read_text(encoding="utf-8"))


def run_pipeline(data_dir: Path, db_path: Path, output_dir: Path, as_of: date | None = None) -> report.Report:
    ensure_source_files(data_dir)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(db_path)) as con:
        load_raw(con, data_dir)
        run_sql_layer(con, "stg")
        run_sql_layer(con, "core")

        failures = run_blocking_checks(con)
        if failures:
            detail = "\n".join(f"- {check.description}: {count}" for check, count in failures)
            raise DataQualityError(f"fallaron controles de calidad, no se publican respuestas:\n{detail}")

        con.execute("CREATE SCHEMA IF NOT EXISTS mart")
        con.execute("CREATE OR REPLACE TABLE mart.params AS SELECT CAST(? AS DATE) AS as_of_override", [as_of])
        run_sql_layer(con, "mart")

        result = report.collect(con)
    report.write_outputs(result, output_dir)
    return result
