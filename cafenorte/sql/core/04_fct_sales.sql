-- Sales of both channels in one fact, in MXN, with the unit cost in force on the sale date.
--
-- POS lines follow CFDI receipt types:
--   I (ingreso)  a sale                                   -> counted
--   E (egreso)   a return or credit note                  -> subtracted
--   P (pago)     payment complement of an earlier invoice -> excluded, would double count
--   N (nómina)   payroll receipt                          -> excluded, not a sale
--   T (traslado) transfer of goods                        -> excluded, not a sale
-- Excluded lines are kept in core.audit_excluded_pos_lines.
--
-- Shopify amounts are converted with the rate of the order date, or the latest earlier
-- rate if that day is missing (ASOF join), which also covers weekend gaps in official rates.
CREATE OR REPLACE TABLE core.fct_sales AS
WITH pos AS (
    SELECT
        'fisico'                 AS channel,
        s.sale_id                AS source_id,
        s.sale_date,
        s.store_id,
        p.product_key,
        s.cfdi_type,
        CASE s.cfdi_type WHEN 'I' THEN 1 WHEN 'E' THEN -1 END AS direction,
        s.quantity,
        s.amount                 AS amount_original,
        s.currency,
        CAST(1 AS DECIMAL(10, 4)) AS fx_rate_to_mxn
    FROM stg.pos_sales AS s
    LEFT JOIN core.dim_product AS p ON p.sku_pos = s.sku_pos
    WHERE s.cfdi_type IN ('I', 'E')
),
ecommerce AS (
    SELECT
        'ecommerce'              AS channel,
        o.order_id               AS source_id,
        o.order_date             AS sale_date,
        CAST(NULL AS VARCHAR)    AS store_id,
        p.product_key,
        CAST(NULL AS VARCHAR)    AS cfdi_type,
        1                        AS direction,
        o.quantity,
        o.amount                 AS amount_original,
        o.currency,
        CASE WHEN o.currency = 'MXN' THEN CAST(1 AS DECIMAL(10, 4)) ELSE fx.rate_to_mxn END AS fx_rate_to_mxn
    FROM stg.shopify_orders AS o
    LEFT JOIN core.dim_product AS p ON p.shopify_handle = o.handle
    ASOF LEFT JOIN stg.fx_rates AS fx
        ON fx.currency = o.currency AND o.order_date >= fx.rate_date
),
unified AS (
    SELECT * FROM pos
    UNION ALL BY NAME
    SELECT * FROM ecommerce
)
SELECT
    u.channel,
    u.source_id,
    u.sale_date,
    u.store_id,
    u.product_key,
    u.cfdi_type,
    u.quantity,
    u.amount_original,
    u.currency,
    u.fx_rate_to_mxn,
    u.direction * u.quantity                           AS net_quantity,
    u.direction * u.amount_original * u.fx_rate_to_mxn AS net_amount_mxn,
    c.unit_cost_mxn,
    u.direction * u.quantity * c.unit_cost_mxn         AS net_cost_mxn
FROM unified AS u
LEFT JOIN core.dim_product_cost AS c
    ON c.product_key = u.product_key
   AND u.sale_date >= c.valid_from
   AND u.sale_date < c.valid_to;
