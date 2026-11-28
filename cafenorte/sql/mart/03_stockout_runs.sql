-- Runs of consecutive zero-stock days per store and product, under two rules:
--   strict : an 'N/A' day breaks the run, because unknown is not zero -> used for P2
--   lenient: an 'N/A' day counts as zero                              -> sensitivity only
-- Consecutive days share the same value of (date - row_number).
CREATE OR REPLACE TABLE mart.stockout_runs AS
WITH strict_days AS (
    SELECT
        store_id,
        product_key,
        snapshot_date,
        snapshot_date - CAST(row_number() OVER (
            PARTITION BY store_id, product_key ORDER BY snapshot_date
        ) AS INTEGER) AS run_id
    FROM core.fct_inventory_daily
    WHERE is_stockout
),
lenient_days AS (
    SELECT
        store_id,
        product_key,
        snapshot_date,
        stock_unknown,
        snapshot_date - CAST(row_number() OVER (
            PARTITION BY store_id, product_key ORDER BY snapshot_date
        ) AS INTEGER) AS run_id
    FROM core.fct_inventory_daily
    WHERE is_stockout OR stock_unknown
)
SELECT
    'strict'           AS rule,
    store_id,
    product_key,
    min(snapshot_date) AS start_date,
    max(snapshot_date) AS end_date,
    count(*)           AS days,
    0                  AS unknown_days
FROM strict_days
GROUP BY store_id, product_key, run_id
UNION ALL
SELECT
    'lenient',
    store_id,
    product_key,
    min(snapshot_date),
    max(snapshot_date),
    count(*),
    count(*) FILTER (WHERE stock_unknown)
FROM lenient_days
GROUP BY store_id, product_key, run_id
HAVING count(*) FILTER (WHERE NOT stock_unknown) > 0;
