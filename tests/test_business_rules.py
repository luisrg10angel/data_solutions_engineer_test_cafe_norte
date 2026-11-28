"""Each test builds a tiny source set containing one known trap and runs the real pipeline
end to end on it, so the rules are tested together with ingestion and the SQL model."""

from datetime import date
from decimal import Decimal

import pytest

from cafenorte.pipeline import DataQualityError
from tests.sources import Sources, daily_stock, order, product, sale, store, zero_stock


def test_returns_are_subtracted_and_non_sale_receipts_are_excluded(build):
    sources = Sources()
    sources.sales = [
        sale("V1", "2026-03-10 10:00:00", "CN-00002", 2, 60.0, "I"),
        sale("V2", "2026-03-11 10:00:00", "CN-00002", 1, 30.0, "E"),
        sale("V3", "2026-03-12 10:00:00", "CN-00002", 2, 60.0, "P"),
        sale("V4", "2026-03-12 10:00:00", "CN-00002", 1, 30.0, "N"),
        sale("V5", "2026-03-12 10:00:00", "CN-00002", 1, 30.0, "T"),
    ]
    con = build(sources)

    units, sales_mxn = con.execute(
        "SELECT sum(net_quantity), sum(net_amount_mxn) FROM core.fct_sales WHERE channel = 'fisico'"
    ).fetchone()
    assert (units, sales_mxn) == (1, 30)
    excluded = dict(con.execute("SELECT cfdi_type, count(*) FROM core.audit_excluded_pos_lines GROUP BY 1").fetchall())
    assert excluded == {"P": 1, "N": 1, "T": 1}


def test_foreign_currency_uses_the_rate_of_the_order_date_or_the_latest_before(build):
    sources = Sources()
    sources.fx = [
        {"fecha": "2026-03-09", "currency": "USD", "rate_to_mxn": 18.0},
        {"fecha": "2026-03-10", "currency": "USD", "rate_to_mxn": 19.0},
        {"fecha": "2026-03-10", "currency": "EUR", "rate_to_mxn": 21.0},
    ]
    sources.orders = [
        order("SHOP-1", "2026-03-10 09:00:00", "taza-dos-002", 1, 10.0, "USD"),
        order("SHOP-2", "2026-03-12 09:00:00", "taza-dos-002", 1, 10.0, "EUR"),
        order("SHOP-3", "2026-03-31 09:00:00", "taza-dos-002", 1, 30.0, "MXN"),
    ]
    con = build(sources)

    amounts = dict(con.execute("SELECT source_id, net_amount_mxn FROM core.fct_sales WHERE channel = 'ecommerce'").fetchall())
    assert amounts == {"SHOP-1": 190, "SHOP-2": 210, "SHOP-3": 30}


def test_stockouts_need_four_consecutive_zero_days_and_unknown_stock_breaks_the_run(build):
    sources = Sources()
    sources.stores = [store("T001"), store("T002"), store("T003"), store("T004")]
    unknown_inside = {date(2026, 2, 1): 0, date(2026, 2, 2): "N/A", date(2026, 2, 3): "N/A", date(2026, 2, 4): 0}
    sources.snapshots = (
        daily_stock("T001", "ERP-PROV-MX-001-A", zero_stock(date(2026, 2, 1), 3))
        + daily_stock("T002", "ERP-PROV-MX-001-A", zero_stock(date(2026, 2, 1), 4))
        + daily_stock("T003", "ERP-PROV-MX-001-A", unknown_inside)
        + daily_stock("T004", "ERP-PROV-MX-001-A", zero_stock(date(2025, 12, 30), 4))
    )
    con = build(sources)

    confirmed = [row[0] for row in con.execute("SELECT tienda FROM mart.p2_tiendas_con_quiebres").fetchall()]
    doubtful = [row[0] for row in con.execute("SELECT tienda FROM mart.p2_quiebres_dudosos_por_na").fetchall()]
    assert confirmed == ["T002", "T004"], "3 days is not 'more than 3'; an episode crossing into the quarter counts in full"
    assert doubtful == ["T003"], "a run that needs 'N/A' to be zero is only a doubtful case"


def test_missing_mappings_are_inferred_from_the_shared_product_number(build):
    sources = Sources()
    sources.orders.append(order("SHOP-2", "2026-03-20 12:00:00", "Café-Uno-001", 1, 15.0))
    con = build(sources)

    links = con.execute(
        "SELECT sku_pos, sku_pos_source, shopify_handle, shopify_handle_source FROM core.dim_product ORDER BY product_key"
    ).fetchall()
    assert links == [
        ("CN-00001", "inferred", "cafe-uno-001", "inferred"),
        ("CN-00002", "explicit", "taza-dos-002", "explicit"),
    ]


def test_margin_uses_the_cost_in_force_on_each_sale_date(build):
    sources = Sources()
    sources.products[0] = product(1, "Café Uno", [("2024-10-01", 10.0), ("2026-03-15", 20.0)])
    sources.sales = [
        sale("V1", "2026-03-14 10:00:00", "CN-00001", 1, 15.0),
        sale("V2", "2026-03-15 10:00:00", "CN-00001", 1, 15.0),
    ]
    con = build(sources)

    costs = dict(con.execute("SELECT source_id, unit_cost_mxn FROM core.fct_sales WHERE channel = 'fisico'").fetchall())
    assert costs == {"V1": 10, "V2": 20}


def test_turnover_only_counts_sales_where_the_erp_tracks_the_stock(build):
    sources = Sources()
    sources.stores.append(store("T002", "Cancún"))
    sources.sales = [
        sale("V1", "2026-03-10 10:00:00", "CN-00001", 5, 75.0, store_id="T001"),
        sale("V2", "2026-03-10 10:00:00", "CN-00001", 50, 750.0, store_id="T002"),
    ]
    con = build(sources)

    units, turnover = con.execute(
        "SELECT unidades_netas_vendidas, rotacion_6m FROM mart.p1_rotacion_inventario WHERE sku_pos = 'CN-00001'"
    ).fetchone()
    assert units == 5, "T002 has no snapshots for this product, so its 50 units are left out"
    assert turnover == Decimal("0.5000"), "5 units over an average stock of 10"


def test_a_month_without_history_has_no_growth_rate(build):
    sources = Sources()
    sources.sales = [
        sale("V1", "2025-03-15 10:00:00", "CN-00002", 1, 100.0),
        sale("V2", "2025-04-15 10:00:00", "CN-00002", 1, 110.0),
    ]
    sources.orders = [order("SHOP-1", "2025-04-20 10:00:00", "taza-dos-002", 1, 50.0)]
    con = build(sources)

    growth = con.execute(
        "SELECT mom_fisico_pct, mom_ecommerce_pct FROM mart.p3_crecimiento_mensual_por_canal WHERE mes = '2025-04'"
    ).fetchone()
    assert growth == (10.0, None)


def test_default_cutoff_is_the_last_day_present_in_every_source(build):
    sources = Sources()
    sources.orders = [order("SHOP-1", "2026-03-20 12:00:00", "taza-dos-002", 1, 30.0)]
    con = build(sources, as_of=None)

    assert con.execute("SELECT as_of_date FROM mart.analysis_windows").fetchone()[0] == date(2026, 3, 20)


def test_customer_personal_data_never_reaches_the_model(build):
    con = build(Sources())

    columns = {row[0] for row in con.execute("SELECT column_name FROM information_schema.columns").fetchall()}
    personal = {"customer_name", "customer_email", "customer_rfc", "shipping_city", "shipping_address"}
    assert not personal & columns


def add_unknown_pos_sku(sources: Sources) -> None:
    sources.sales.append(sale("V9", "2026-03-15 10:00:00", "CN-00099", 1, 10.0))


def add_contradicting_mapping(sources: Sources) -> None:
    sources.mappings.append({"sku_pos": "CN-00001", "sku_erp": "ERP-PROV-MX-002-B", "handle": None})


def corrupt_a_stock_value(sources: Sources) -> None:
    sources.snapshots[0]["cantidad_en_stock"] = "sin dato"


@pytest.mark.parametrize(
    ("corrupt", "expected_message"),
    [
        (add_unknown_pos_sku, "sin producto del catálogo"),
        (add_contradicting_mapping, "contradicen"),
        (corrupt_a_stock_value, "no numéricos"),
    ],
)
def test_pipeline_stops_instead_of_publishing_numbers_it_cannot_reconcile(build, corrupt, expected_message):
    sources = Sources()
    corrupt(sources)
    with pytest.raises(DataQualityError, match=expected_message):
        build(sources)
