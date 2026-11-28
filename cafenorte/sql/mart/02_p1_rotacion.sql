-- P1. Inventory turnover per SKU over the last 6 complete months, physical stores only:
-- snapshots are per store and Shopify orders do not say which stock fulfils them.
--
-- turnover = net units sold / average daily units on hand
--
-- Both terms are summed over the store-SKU pairs the ERP tracks. Sales of pairs without
-- snapshots are left out, so the numerator and denominator describe the same stock;
-- otherwise SKUs tracked in few stores would look like they rotate much faster.
-- 'N/A' days are left out of the average instead of counting as zero.
CREATE OR REPLACE VIEW mart.p1_rotacion_inventario AS
WITH w AS (SELECT * FROM mart.analysis_windows),
stock AS (
    SELECT i.store_id, i.product_key, avg(i.stock_qty) AS avg_stock_qty
    FROM core.fct_inventory_daily AS i
    CROSS JOIN w
    WHERE i.snapshot_date BETWEEN w.last_6m_start AND w.period_end
    GROUP BY i.store_id, i.product_key
),
sold AS (
    SELECT s.store_id, s.product_key, sum(s.net_quantity) AS net_units
    FROM core.fct_sales AS s
    CROSS JOIN w
    WHERE s.channel = 'fisico'
      AND s.sale_date BETWEEN w.last_6m_start AND w.period_end
    GROUP BY s.store_id, s.product_key
),
by_product AS (
    SELECT
        st.product_key,
        count(*)                       AS stores_tracked,
        sum(coalesce(so.net_units, 0)) AS net_units,
        sum(st.avg_stock_qty)          AS avg_stock_qty
    FROM stock AS st
    LEFT JOIN sold AS so USING (store_id, product_key)
    GROUP BY st.product_key
),
turnover AS (
    -- A product with no stock has no turnover, and one with no sales has no finite
    -- days of inventory: both stay NULL instead of dividing by zero.
    SELECT *, net_units / nullif(avg_stock_qty, 0) AS turnover_6m
    FROM by_product
)
SELECT
    row_number() OVER (ORDER BY t.turnover_6m DESC NULLS LAST, p.sku_pos) AS posicion,
    p.sku_pos,
    p.sku_erp,
    p.product_name                                                    AS producto,
    p.category                                                        AS categoria,
    p.sku_pos_source                                                  AS origen_mapeo_pos,
    t.stores_tracked                                                  AS tiendas_con_inventario,
    t.net_units                                                       AS unidades_netas_vendidas,
    round(t.avg_stock_qty, 1)                                         AS stock_promedio_unidades,
    CAST(t.turnover_6m AS DECIMAL(10, 4))                             AS rotacion_6m,
    CAST(round(w.last_6m_days / nullif(t.turnover_6m, 0)) AS INTEGER) AS dias_de_inventario
FROM turnover AS t
JOIN core.dim_product AS p USING (product_key)
CROSS JOIN w
ORDER BY posicion;

CREATE OR REPLACE VIEW mart.p1_top10_rotacion AS
SELECT * FROM mart.p1_rotacion_inventario
WHERE posicion <= 10
ORDER BY posicion;
