-- Daily stock per store and product. Unknown stock ('N/A' in the ERP) stays NULL and is
-- never treated as a stockout.
CREATE OR REPLACE TABLE core.fct_inventory_daily AS
SELECT
    s.snapshot_date,
    s.store_id,
    p.product_key,
    s.stock_qty,
    s.stock_qty IS NULL              AS stock_unknown,
    coalesce(s.stock_qty = 0, false) AS is_stockout
FROM stg.erp_snapshots AS s
LEFT JOIN core.dim_product AS p USING (sku_erp);
