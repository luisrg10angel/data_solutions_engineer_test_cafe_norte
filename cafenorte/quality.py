"""Blocking data-quality gates, evaluated after the core model is built and before any
answer is published. Each check counts offending rows; anything above zero stops the run."""

from dataclasses import dataclass

import duckdb


@dataclass(frozen=True)
class Check:
    description: str
    sql: str


BLOCKING_CHECKS = (
    Check(
        "Valores de stock no numéricos distintos de 'N/A'",
        "SELECT count(*) FROM stg.erp_snapshots WHERE stock_qty IS NULL AND stock_raw <> 'N/A'",
    ),
    Check(
        "Mapeos explícitos que contradicen el número de producto compartido",
        """
        SELECT count(*) FROM stg.erp_sku_mappings
        WHERE product_number(sku_pos) IS NULL
           OR (sku_erp IS NOT NULL AND product_number(sku_erp) IS DISTINCT FROM product_number(sku_pos))
           OR (handle IS NOT NULL AND product_number(handle) IS DISTINCT FROM product_number(sku_pos))
        """,
    ),
    Check(
        "Productos del catálogo con llave nula o códigos POS / Shopify repetidos",
        """
        SELECT count(*) FILTER (WHERE product_key IS NULL)
             + count(product_key) - count(DISTINCT product_key)
             + count(sku_pos) - count(DISTINCT sku_pos)
             + count(shopify_handle) - count(DISTINCT shopify_handle)
        FROM core.dim_product
        """,
    ),
    Check(
        "Ventas u órdenes sin producto del catálogo",
        "SELECT count(*) FROM core.fct_sales WHERE product_key IS NULL",
    ),
    Check(
        "Snapshots de inventario sin producto del catálogo",
        "SELECT count(*) FROM core.fct_inventory_daily WHERE product_key IS NULL",
    ),
    Check(
        "Ventas sin costo vigente a la fecha de venta",
        "SELECT count(*) FROM core.fct_sales WHERE unit_cost_mxn IS NULL",
    ),
    Check(
        "Órdenes en moneda extranjera sin tipo de cambio",
        "SELECT count(*) FROM core.fct_sales WHERE fx_rate_to_mxn IS NULL",
    ),
    Check(
        "Líneas del POS en una moneda distinta de MXN (el modelo asume MXN)",
        "SELECT count(*) FROM stg.pos_sales WHERE currency <> 'MXN'",
    ),
    Check(
        "Líneas del POS con un tipo de comprobante no reconocido",
        "SELECT count(*) FROM stg.pos_sales WHERE cfdi_type NOT IN ('I', 'E', 'P', 'N', 'T')",
    ),
    Check(
        "Líneas del POS que no llegaron ni a ventas ni a la auditoría de excluidas",
        """
        SELECT abs((SELECT count(*) FROM stg.pos_sales)
                 - (SELECT count(*) FROM core.fct_sales WHERE channel = 'fisico')
                 - (SELECT count(*) FROM core.audit_excluded_pos_lines))
        """,
    ),
    Check(
        "Órdenes de Shopify que no llegaron a ventas",
        """
        SELECT abs((SELECT count(*) FROM stg.shopify_orders)
                 - (SELECT count(*) FROM core.fct_sales WHERE channel = 'ecommerce'))
        """,
    ),
    Check(
        "Identificadores de venta u orden duplicados",
        "SELECT count(*) - count(DISTINCT (channel, source_id)) FROM core.fct_sales",
    ),
    Check(
        "Snapshots duplicados para la misma fecha, tienda y producto",
        """
        SELECT count(*) FROM (
            SELECT 1 FROM core.fct_inventory_daily
            GROUP BY snapshot_date, store_id, product_key
            HAVING count(*) > 1
        )
        """,
    ),
)


def run_blocking_checks(con: duckdb.DuckDBPyConnection) -> list[tuple[Check, int]]:
    """Return the checks that failed, with their number of offending rows."""
    failures = []
    for check in BLOCKING_CHECKS:
        offending = con.execute(check.sql).fetchone()[0]
        if offending:
            failures.append((check, offending))
    return failures
