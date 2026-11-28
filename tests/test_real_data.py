"""Checks on the real CaféNorte files. Skipped when the data is not in data/raw.

The expected answers come from an exploratory analysis written independently in PowerShell
before this pipeline existed (see AI_LOG.md): two implementations agreeing on every answer is
the evidence that the numbers are right, not just that the code runs."""

from pathlib import Path

import duckdb
import pytest

from cafenorte.ingest import SOURCE_FILES
from cafenorte.pipeline import run_pipeline

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
HAS_DATA = all((DATA_DIR / name).is_file() for name in SOURCE_FILES) or any(DATA_DIR.glob("*.zip"))

pytestmark = pytest.mark.skipif(not HAS_DATA, reason="copia datos_cafenorte.zip en data/raw para correr estas pruebas")


@pytest.fixture(scope="module")
def model(tmp_path_factory):
    workdir = tmp_path_factory.mktemp("real")
    run_pipeline(DATA_DIR, workdir / "cafenorte.duckdb", workdir / "output")
    con = duckdb.connect(str(workdir / "cafenorte.duckdb"), read_only=True)
    yield con
    con.close()


def column(con: duckdb.DuckDBPyConnection, sql: str) -> list:
    return [row[0] for row in con.execute(sql).fetchall()]


def test_physical_net_sales_reconcile_with_the_pos_file(model):
    from_source = model.execute("""
        SELECT sum(CASE tipo_comprobante
                       WHEN 'I' THEN CAST(monto AS DECIMAL(12, 2))
                       WHEN 'E' THEN -CAST(monto AS DECIMAL(12, 2))
                   END)
        FROM raw.pos_sales
    """).fetchone()[0]
    from_model = model.execute("SELECT sum(net_amount_mxn) FROM core.fct_sales WHERE channel = 'fisico'").fetchone()[0]
    assert from_model == from_source


def test_ecommerce_sales_reconcile_with_the_shopify_file_at_daily_rates(model):
    from_source = model.execute("""
        SELECT sum(CAST(o.amount AS DECIMAL(12, 2)) * coalesce(CAST(r.rate_to_mxn AS DECIMAL(10, 4)), 1))
        FROM raw.shopify_orders AS o
        LEFT JOIN raw.fx_rates AS r
          ON r.currency = o.currency
         AND CAST(r.fecha AS DATE) = CAST(CAST(o.fecha AS TIMESTAMP) AS DATE)
    """).fetchone()[0]
    from_model = model.execute("SELECT sum(net_amount_mxn) FROM core.fct_sales WHERE channel = 'ecommerce'").fetchone()[0]
    assert from_model == from_source


def test_every_explicit_mapping_follows_the_shared_product_number(model):
    explicit, consistent = model.execute("""
        SELECT count(*), count(*) FILTER (WHERE product_number(sku_pos) = product_number(sku_erp))
        FROM stg.erp_sku_mappings
        WHERE sku_erp IS NOT NULL
    """).fetchone()
    assert explicit == consistent == 60


def test_p1_top10_matches_the_independent_analysis(model):
    assert column(model, "SELECT sku_pos FROM mart.p1_top10_rotacion ORDER BY posicion") == [
        "CN-00049", "CN-00068", "CN-00015", "CN-00067", "CN-00036",
        "CN-00047", "CN-00069", "CN-00053", "CN-00012", "CN-00052",
    ]


def test_p2_matches_the_independent_analysis(model):
    assert column(model, "SELECT tienda FROM mart.p2_tiendas_con_quiebres") == ["T015", "T023", "T038"]
    assert column(model, "SELECT tienda FROM mart.p2_quiebres_dudosos_por_na") == ["T016"]


def test_p3_matches_the_independent_analysis(model):
    rows = {
        row[0]: row[1:]
        for row in model.execute(
            "SELECT mes, venta_fisico_mxn, venta_ecommerce_mxn, mom_ecommerce_pct FROM mart.p3_crecimiento_mensual_por_canal"
        ).fetchall()
    }
    assert len(rows) == 12
    physical, ecommerce, first_ecommerce_growth = rows["2025-04"]
    assert float(physical) == pytest.approx(1_532_102, abs=1)
    assert float(ecommerce) == pytest.approx(383_213, abs=1)
    assert first_ecommerce_growth is None, "Shopify history starts in April 2025"


def test_p4_matches_the_independent_analysis(model):
    rows = model.execute(
        "SELECT sku_pos, tiendas_con_margen_negativo, tiendas_que_lo_venden FROM mart.p4_productos_margen_negativo"
    ).fetchall()
    assert sorted(rows) == [("CN-00001", 40, 40), ("CN-00002", 40, 40), ("CN-00015", 40, 40)]
