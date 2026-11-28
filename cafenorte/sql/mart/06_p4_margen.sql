-- P4. Products sold below cost, and where. Margin = net sales - net units x unit cost in
-- force on each sale date. The question has no time window, so the full history is used.
CREATE OR REPLACE VIEW mart.margin_by_product_store AS
SELECT
    product_key,
    channel,
    store_id,
    sum(net_quantity)                  AS net_units,
    sum(net_amount_mxn)                AS net_sales_mxn,
    sum(net_cost_mxn)                  AS cost_mxn,
    sum(net_amount_mxn - net_cost_mxn) AS margin_mxn
FROM core.fct_sales
GROUP BY product_key, channel, store_id;

CREATE OR REPLACE VIEW mart.p4_productos_margen_negativo AS
SELECT
    p.sku_pos,
    p.sku_erp,
    p.product_name                                                     AS producto,
    p.sku_pos_source                                                   AS origen_mapeo_pos,
    count(*) FILTER (WHERE m.channel = 'fisico' AND m.margin_mxn < 0)  AS tiendas_con_margen_negativo,
    count(*) FILTER (WHERE m.channel = 'fisico')                       AS tiendas_que_lo_venden,
    coalesce(bool_or(m.channel = 'ecommerce' AND m.margin_mxn < 0), false) AS negativo_en_ecommerce,
    round(sum(m.net_sales_mxn) / sum(m.net_units), 2)                  AS precio_promedio_mxn,
    round(sum(m.cost_mxn) / sum(m.net_units), 2)                       AS costo_promedio_mxn,
    round(sum(m.net_sales_mxn), 2)                                     AS venta_neta_mxn,
    round(sum(m.margin_mxn), 2)                                        AS margen_mxn,
    round(100 * sum(m.margin_mxn) / sum(m.net_sales_mxn), 1)           AS margen_pct
FROM mart.margin_by_product_store AS m
JOIN core.dim_product AS p USING (product_key)
GROUP BY ALL
HAVING count(*) FILTER (WHERE m.margin_mxn < 0) > 0
ORDER BY margen_mxn;

CREATE OR REPLACE VIEW mart.p4_margen_negativo_por_tienda AS
SELECT
    p.sku_pos,
    p.product_name                                 AS producto,
    coalesce(m.store_id, 'ECOMMERCE')              AS tienda,
    coalesce(s.city, 'Shopify')                    AS ciudad,
    m.net_units                                    AS unidades_netas,
    round(m.net_sales_mxn, 2)                      AS venta_neta_mxn,
    round(m.cost_mxn, 2)                           AS costo_mxn,
    round(m.margin_mxn, 2)                         AS margen_mxn,
    round(100 * m.margin_mxn / m.net_sales_mxn, 1) AS margen_pct
FROM mart.margin_by_product_store AS m
JOIN core.dim_product AS p USING (product_key)
LEFT JOIN core.dim_store AS s USING (store_id)
WHERE m.margin_mxn < 0
ORDER BY p.sku_pos, tienda;
