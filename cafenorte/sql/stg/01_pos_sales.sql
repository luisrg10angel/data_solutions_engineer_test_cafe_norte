-- POS receipt lines with proper types. Every source line is kept: filtering by receipt
-- type happens in core, so that excluded lines remain auditable.
-- `fecha_hora` is the store's local time: the hourly sales profile (7-21 h) is identical
-- in all nine time zones, which would not happen if it were a single central clock.
CREATE OR REPLACE TABLE stg.pos_sales AS
SELECT
    venta_id                                    AS sale_id,
    CAST(fecha_hora AS TIMESTAMP)               AS sold_at_local,
    CAST(CAST(fecha_hora AS TIMESTAMP) AS DATE) AS sale_date,
    upper(trim(tienda_id))                      AS store_id,
    upper(trim(sku))                            AS sku_pos,
    CAST(cantidad AS INTEGER)                   AS quantity,
    CAST(monto AS DECIMAL(12, 2))               AS amount,
    upper(trim(moneda))                         AS currency,
    upper(trim(tipo_comprobante))               AS cfdi_type
FROM raw.pos_sales;
