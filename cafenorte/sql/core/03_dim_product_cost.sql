-- Cost history as half-open validity intervals [valid_from, valid_to).
CREATE OR REPLACE TABLE core.dim_product_cost AS
SELECT
    p.product_key,
    c.sku_erp,
    c.valid_from,
    coalesce(
        lead(c.valid_from) OVER (PARTITION BY c.sku_erp ORDER BY c.valid_from),
        DATE '9999-12-31'
    ) AS valid_to,
    c.unit_cost_mxn,
    c.supplier
FROM stg.erp_product_costs AS c
JOIN core.dim_product AS p USING (sku_erp);
