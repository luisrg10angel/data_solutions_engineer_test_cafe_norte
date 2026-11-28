-- Daily stock snapshots. The ERP writes 'N/A' when it has no count: that is unknown
-- stock, not zero stock, so it becomes NULL. TRY_CAST would also hide any other bad
-- value, so `stock_raw` is kept and a blocking check (quality.py) requires every NULL
-- to come from 'N/A'.
CREATE OR REPLACE TABLE stg.erp_snapshots AS
SELECT
    CAST(s.fecha AS DATE)                      AS snapshot_date,
    upper(trim(s.tienda_id))                   AS store_id,
    upper(trim(s.sku_erp))                     AS sku_erp,
    trim(s.cantidad_en_stock)                  AS stock_raw,
    TRY_CAST(s.cantidad_en_stock AS INTEGER)   AS stock_qty
FROM (SELECT unnest(snapshots) AS s FROM raw.erp_document);
