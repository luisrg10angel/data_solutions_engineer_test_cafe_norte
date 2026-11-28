-- Shopify orders (one product per order). `fecha` carries no UTC offset; its hourly
-- profile peaks at 12-15 h, which matches local shopping hours, so it is treated as the
-- shop's local time (America/Mexico_City). `amount` is in the order's own currency.
-- Handles are normalised exactly like the ERP mapping handles before any join.
CREATE OR REPLACE TABLE stg.shopify_orders AS
SELECT
    order_id,
    CAST(fecha AS TIMESTAMP)                   AS ordered_at_local,
    CAST(CAST(fecha AS TIMESTAMP) AS DATE)     AS order_date,
    lower(strip_accents(trim(product_handle))) AS handle,
    CAST(cantidad AS INTEGER)                  AS quantity,
    CAST(amount AS DECIMAL(12, 2))             AS amount,
    upper(trim(currency))                      AS currency
FROM raw.shopify_orders;
