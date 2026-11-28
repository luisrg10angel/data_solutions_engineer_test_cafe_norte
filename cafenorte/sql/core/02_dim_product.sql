-- One row per ERP catalog product (the product master) with its POS SKU and Shopify
-- handle. A link comes from the ERP mapping when it exists ('explicit'); otherwise it is
-- filled with the code that carries the same product number ('inferred'). The rule holds
-- for every explicit mapping, and quality.py stops the run if that ever changes.
CREATE OR REPLACE TABLE core.dim_product AS
WITH catalog AS (
    SELECT product_number(sku_erp) AS product_key, sku_erp, product_name, category
    FROM stg.erp_products
),
pos_codes AS (
    SELECT DISTINCT sku_pos, product_number(sku_pos) AS product_key
    FROM (
        SELECT sku_pos FROM stg.pos_sales
        UNION
        SELECT sku_pos FROM stg.erp_sku_mappings
    )
),
shop_handles AS (
    SELECT DISTINCT handle, product_number(handle) AS product_key
    FROM (
        SELECT handle FROM stg.shopify_orders
        UNION
        SELECT handle FROM stg.erp_sku_mappings WHERE handle IS NOT NULL
    )
),
pos_link AS (
    SELECT
        c.product_key,
        coalesce(m.sku_pos, p.sku_pos) AS sku_pos,
        CASE
            WHEN m.sku_pos IS NOT NULL THEN 'explicit'
            WHEN p.sku_pos IS NOT NULL THEN 'inferred'
        END AS sku_pos_source
    FROM catalog AS c
    LEFT JOIN stg.erp_sku_mappings AS m ON m.sku_erp = c.sku_erp
    LEFT JOIN pos_codes AS p ON p.product_key = c.product_key
),
handle_link AS (
    SELECT
        l.product_key,
        coalesce(m.handle, h.handle) AS shopify_handle,
        CASE
            WHEN m.handle IS NOT NULL THEN 'explicit'
            WHEN h.handle IS NOT NULL THEN 'inferred'
        END AS shopify_handle_source
    FROM pos_link AS l
    LEFT JOIN stg.erp_sku_mappings AS m ON m.sku_pos = l.sku_pos AND m.handle IS NOT NULL
    LEFT JOIN shop_handles AS h ON h.product_key = l.product_key
)
SELECT
    c.product_key,
    c.sku_erp,
    pl.sku_pos,
    pl.sku_pos_source,
    hl.shopify_handle,
    hl.shopify_handle_source,
    c.product_name,
    c.category
FROM catalog AS c
JOIN pos_link AS pl USING (product_key)
JOIN handle_link AS hl USING (product_key);
