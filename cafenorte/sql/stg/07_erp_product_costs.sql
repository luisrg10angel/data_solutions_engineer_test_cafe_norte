-- Unit cost history: each entry applies from `fecha_vigencia` until the next one.
CREATE OR REPLACE TABLE stg.erp_product_costs AS
SELECT
    sku_erp,
    CAST(c.fecha_vigencia AS DATE)      AS valid_from,
    CAST(c.costo_mxn AS DECIMAL(12, 2)) AS unit_cost_mxn,
    c.proveedor                         AS supplier
FROM (
    SELECT upper(trim(p.sku_erp)) AS sku_erp, unnest(p.cost_history) AS c
    FROM (SELECT unnest(catalogo.productos) AS p FROM raw.erp_document)
);
