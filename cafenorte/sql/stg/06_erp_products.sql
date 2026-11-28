-- Product master. Names are not unique (e.g. six different SKUs are called
-- "Termo Mercancia"), so nothing downstream joins on the name.
CREATE OR REPLACE TABLE stg.erp_products AS
SELECT
    upper(trim(p.sku_erp)) AS sku_erp,
    p.nombre               AS product_name,
    p.categoria            AS category
FROM (SELECT unnest(catalogo.productos) AS p FROM raw.erp_document);
