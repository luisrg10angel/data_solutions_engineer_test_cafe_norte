-- Store master exactly as the ERP defines it. It does not match the client's own
-- description (15 cities, and Monterrey / Chihuahua labelled "centro"); that is listed as
-- an open question rather than corrected here.
CREATE OR REPLACE TABLE core.dim_store AS
SELECT store_id, city, region, timezone
FROM stg.erp_stores;
