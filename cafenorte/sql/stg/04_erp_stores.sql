CREATE OR REPLACE TABLE stg.erp_stores AS
SELECT
    upper(trim(s.tienda_id)) AS store_id,
    s.ciudad                 AS city,
    s.region                 AS region,
    s.timezone               AS timezone
FROM (SELECT unnest(tiendas_info) AS s FROM raw.erp_document);
