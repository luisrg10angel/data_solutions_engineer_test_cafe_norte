-- Daily exchange rates to MXN. Not listed among the client's sources, but it is the only
-- way to put USD and EUR Shopify orders on the same footing as MXN sales.
CREATE OR REPLACE TABLE stg.fx_rates AS
SELECT
    CAST(fecha AS DATE)                 AS rate_date,
    upper(trim(currency))               AS currency,
    CAST(rate_to_mxn AS DECIMAL(10, 4)) AS rate_to_mxn
FROM raw.fx_rates;
