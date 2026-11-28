-- Code crosswalk kept in the ERP. It is incomplete: some POS SKUs have no row, and some
-- rows have no ERP code or no Shopify handle. Gaps are resolved in core.dim_product.
CREATE OR REPLACE TABLE stg.erp_sku_mappings AS
SELECT
    upper(nullif(trim(m.sku_pos), ''))               AS sku_pos,
    upper(nullif(trim(m.sku_erp), ''))               AS sku_erp,
    lower(strip_accents(nullif(trim(m.handle), ''))) AS handle
FROM (SELECT unnest(sku_mappings) AS m FROM raw.erp_document);
