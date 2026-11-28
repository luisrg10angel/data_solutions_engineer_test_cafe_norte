-- What the pipeline found in the sources and how it handled it, recomputed on every run.
CREATE OR REPLACE VIEW mart.perfil_calidad_datos AS
WITH w AS (SELECT * FROM mart.analysis_windows)
SELECT hallazgo, filas, tratamiento
FROM (
    SELECT 1 AS orden, 'Devoluciones del POS (comprobante E)' AS hallazgo, count(*) AS filas,
           'Restan unidades y venta (venta neta = I - E)' AS tratamiento
    FROM stg.pos_sales WHERE cfdi_type = 'E'
    UNION ALL
    SELECT 2, 'Comprobantes del POS que no son venta (P pago, N nómina, T traslado)', count(*),
           'Excluidos; quedan en core.audit_excluded_pos_lines con su motivo'
    FROM core.audit_excluded_pos_lines
    UNION ALL
    SELECT 3, 'Productos cuyo SKU del POS no tiene mapeo explícito en el ERP', count(*),
           'Vinculados por el número de producto compartido (origen = inferred)'
    FROM core.dim_product WHERE sku_pos_source = 'inferred'
    UNION ALL
    SELECT 4, 'Productos de Shopify cuyo handle no tiene mapeo explícito en el ERP', count(*),
           'Vinculados por el número de producto compartido (origen = inferred)'
    FROM core.dim_product WHERE shopify_handle_source = 'inferred'
    UNION ALL
    SELECT 5, 'Órdenes de Shopify en USD o EUR', count(*),
           'Convertidas a MXN con el tipo de cambio de la fecha de la orden'
    FROM stg.shopify_orders WHERE currency <> 'MXN'
    UNION ALL
    SELECT 6, 'Días con EUR exactamente en 22.0000 (posible tope en la fuente)', count(*),
           'Se usan tal cual; se reporta para validar con el cliente'
    FROM stg.fx_rates WHERE currency = 'EUR' AND rate_to_mxn = 22
    UNION ALL
    SELECT 7, 'Snapshots de inventario con stock ''N/A''', count(*),
           'Stock desconocido (NULL): no cuenta como quiebre ni entra al promedio'
    FROM core.fct_inventory_daily WHERE stock_unknown
    UNION ALL
    SELECT 8, 'Ventas físicas de los últimos 6 meses en pares tienda-SKU sin inventario en el ERP', count(*),
           'Fuera del cálculo de rotación (P1) para comparar ventas y stock de los mismos pares'
    FROM core.fct_sales AS f
    CROSS JOIN w
    WHERE f.channel = 'fisico'
      AND f.sale_date BETWEEN w.last_6m_start AND w.period_end
      AND NOT EXISTS (
          SELECT 1 FROM core.fct_inventory_daily AS i
          WHERE i.store_id = f.store_id AND i.product_key = f.product_key
      )
)
ORDER BY orden;
