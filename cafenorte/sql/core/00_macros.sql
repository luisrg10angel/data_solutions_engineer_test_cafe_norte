-- The three code systems share one product number:
--   POS      CN-00015                -> 15
--   ERP      ERP-PROV-MX-015-D       -> 15
--   Shopify  especial-cafe-molido-015 -> 15
-- Anything that does not follow these formats returns NULL instead of a guess.
CREATE OR REPLACE MACRO product_number(code) AS TRY_CAST(
    CASE
        WHEN regexp_full_match(code, 'CN-\d{5}')                THEN substr(code, 4)
        WHEN regexp_full_match(code, 'ERP-PROV-MX-\d{3}-[A-Z]') THEN substr(code, 13, 3)
        WHEN regexp_full_match(code, '[a-z0-9-]+-\d{3}')        THEN right(code, 3)
    END AS INTEGER
);
