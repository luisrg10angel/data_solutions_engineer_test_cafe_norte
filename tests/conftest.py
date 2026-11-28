from datetime import date

import duckdb
import pytest

from cafenorte.pipeline import run_pipeline
from tests.sources import AS_OF, Sources


@pytest.fixture
def build(tmp_path):
    """Write the given sources, run the whole pipeline on them and return a read-only
    connection to the resulting model."""
    connections = []

    def _build(sources: Sources, as_of: date | None = AS_OF) -> duckdb.DuckDBPyConnection:
        data_dir = tmp_path / "raw"
        sources.write(data_dir)
        db_path = tmp_path / "model.duckdb"
        run_pipeline(data_dir, db_path, tmp_path / "output", as_of)
        con = duckdb.connect(str(db_path), read_only=True)
        connections.append(con)
        return con

    yield _build
    for con in connections:
        con.close()
