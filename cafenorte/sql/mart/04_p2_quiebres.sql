-- P2. Stockouts of more than 3 consecutive days (4 or more) in the last complete quarter.
-- Runs are measured over the full history and kept when they overlap the quarter, so an
-- episode that started before the quarter is measured in full.
CREATE OR REPLACE VIEW mart.p2_episodios_quiebre AS
SELECT
    r.store_id     AS tienda,
    s.city         AS ciudad,
    p.sku_erp,
    p.product_name AS producto,
    r.start_date   AS inicio,
    r.end_date     AS fin,
    r.days         AS dias_consecutivos
FROM mart.stockout_runs AS r
JOIN core.dim_store AS s USING (store_id)
JOIN core.dim_product AS p USING (product_key)
CROSS JOIN mart.analysis_windows AS w
WHERE r.rule = 'strict'
  AND r.days > 3
  AND r.end_date >= w.last_quarter_start
  AND r.start_date <= w.last_quarter_end
ORDER BY tienda, inicio;

CREATE OR REPLACE VIEW mart.p2_tiendas_con_quiebres AS
SELECT
    tienda,
    ciudad,
    count(*)                AS episodios,
    count(DISTINCT sku_erp) AS skus_afectados,
    max(dias_consecutivos)  AS max_dias_consecutivos
FROM mart.p2_episodios_quiebre
GROUP BY tienda, ciudad
ORDER BY tienda;

-- Runs that pass the threshold only if 'N/A' days were zeros. Reported apart so the
-- client can confirm them; they are not part of the answer.
CREATE OR REPLACE VIEW mart.p2_quiebres_dudosos_por_na AS
SELECT
    r.store_id     AS tienda,
    s.city         AS ciudad,
    p.sku_erp,
    p.product_name AS producto,
    r.start_date   AS inicio,
    r.end_date     AS fin,
    r.days         AS dias_si_na_fuera_cero,
    r.unknown_days AS dias_con_na
FROM mart.stockout_runs AS r
JOIN core.dim_store AS s USING (store_id)
JOIN core.dim_product AS p USING (product_key)
CROSS JOIN mart.analysis_windows AS w
WHERE r.rule = 'lenient'
  AND r.days > 3
  AND r.unknown_days > 0
  AND r.end_date >= w.last_quarter_start
  AND r.start_date <= w.last_quarter_end
  AND NOT EXISTS (
      SELECT 1
      FROM mart.stockout_runs AS confirmed
      WHERE confirmed.rule = 'strict'
        AND confirmed.days > 3
        AND confirmed.store_id = r.store_id
        AND confirmed.product_key = r.product_key
        AND confirmed.start_date <= r.end_date
        AND confirmed.end_date >= r.start_date
  )
ORDER BY tienda, inicio;
