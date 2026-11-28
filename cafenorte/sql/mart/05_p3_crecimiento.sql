-- P3. Month-over-month growth of net sales by channel over the last 12 complete months,
-- in MXN. A month spine keeps months without records as NULL instead of skipping them:
-- Shopify history starts in April 2025, so its first growth rate is undefined, not
-- infinite. Growth of the daily average removes the effect of 28/30/31-day months.
CREATE OR REPLACE VIEW mart.p3_serie_mensual_por_canal AS
WITH w AS (SELECT * FROM mart.analysis_windows),
months AS (
    SELECT CAST(unnest(generate_series(
        CAST(w.last_12m_start - INTERVAL 1 MONTH AS TIMESTAMP),
        CAST(w.period_end AS TIMESTAMP),
        INTERVAL 1 MONTH
    )) AS DATE) AS month_start
    FROM w
),
spine AS (
    SELECT m.month_start, c.channel
    FROM months AS m
    CROSS JOIN (VALUES ('fisico'), ('ecommerce')) AS c(channel)
),
monthly AS (
    SELECT
        channel,
        CAST(date_trunc('month', sale_date) AS DATE) AS month_start,
        sum(net_amount_mxn)                          AS net_sales_mxn
    FROM core.fct_sales
    GROUP BY ALL
),
series AS (
    SELECT
        s.channel,
        s.month_start,
        m.net_sales_mxn,
        m.net_sales_mxn / day(last_day(s.month_start)) AS avg_daily_sales_mxn
    FROM spine AS s
    LEFT JOIN monthly AS m USING (channel, month_start)
),
with_previous AS (
    SELECT
        *,
        lag(net_sales_mxn) OVER (PARTITION BY channel ORDER BY month_start)       AS prev_net_sales_mxn,
        lag(avg_daily_sales_mxn) OVER (PARTITION BY channel ORDER BY month_start) AS prev_avg_daily_sales_mxn
    FROM series
)
SELECT
    channel                                                              AS canal,
    strftime(month_start, '%Y-%m')                                       AS mes,
    round(net_sales_mxn, 2)                                              AS venta_neta_mxn,
    round(100 * (net_sales_mxn / prev_net_sales_mxn - 1), 1)             AS crecimiento_mom_pct,
    round(avg_daily_sales_mxn, 2)                                        AS venta_diaria_promedio_mxn,
    round(100 * (avg_daily_sales_mxn / prev_avg_daily_sales_mxn - 1), 1) AS crecimiento_mom_diario_pct
FROM with_previous
CROSS JOIN w
WHERE month_start >= w.last_12m_start
ORDER BY CASE channel WHEN 'fisico' THEN 1 ELSE 2 END, month_start;

CREATE OR REPLACE VIEW mart.p3_crecimiento_mensual_por_canal AS
SELECT
    mes,
    f.venta_neta_mxn                                                        AS venta_fisico_mxn,
    f.crecimiento_mom_pct                                                   AS mom_fisico_pct,
    e.venta_neta_mxn                                                        AS venta_ecommerce_mxn,
    e.crecimiento_mom_pct                                                   AS mom_ecommerce_pct,
    round(100 * e.venta_neta_mxn / (f.venta_neta_mxn + e.venta_neta_mxn), 1) AS participacion_ecommerce_pct
FROM mart.p3_serie_mensual_por_canal AS f
JOIN mart.p3_serie_mensual_por_canal AS e USING (mes)
WHERE f.canal = 'fisico'
  AND e.canal = 'ecommerce'
ORDER BY mes;
