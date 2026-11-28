-- Analysis windows anchored to the data, never to today's date: the sources end on
-- 2026-03-31, so CURRENT_DATE would leave every window empty. The default anchor is the
-- last day present in all three sources; `mart.params` (set by the pipeline) can override
-- it. Windows only contain complete months / quarters.
CREATE OR REPLACE TABLE mart.analysis_windows AS
WITH anchor AS (
    SELECT coalesce(
        (SELECT as_of_override FROM mart.params),
        least(
            (SELECT max(sale_date) FROM stg.pos_sales),
            (SELECT max(order_date) FROM stg.shopify_orders),
            (SELECT max(snapshot_date) FROM stg.erp_snapshots)
        )
    ) AS as_of_date
),
bounds AS (
    SELECT
        as_of_date,
        CAST(date_trunc('month', as_of_date + 1) AS DATE)   AS next_month_start,
        CAST(date_trunc('quarter', as_of_date + 1) AS DATE) AS next_quarter_start
    FROM anchor
)
SELECT
    as_of_date,
    next_month_start - 1                                          AS period_end,
    CAST(next_month_start - INTERVAL 6 MONTH AS DATE)             AS last_6m_start,
    datediff('day', CAST(next_month_start - INTERVAL 6 MONTH AS DATE), next_month_start) AS last_6m_days,
    CAST(next_quarter_start - INTERVAL 3 MONTH AS DATE)           AS last_quarter_start,
    next_quarter_start - 1                                        AS last_quarter_end,
    CAST(next_month_start - INTERVAL 12 MONTH AS DATE)            AS last_12m_start
FROM bounds;
