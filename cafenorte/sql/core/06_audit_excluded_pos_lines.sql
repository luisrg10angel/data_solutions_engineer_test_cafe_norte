-- POS lines that are not sales, kept with the reason so every source line is accounted for.
CREATE OR REPLACE TABLE core.audit_excluded_pos_lines AS
SELECT
    sale_id,
    sale_date,
    store_id,
    sku_pos,
    quantity,
    amount,
    cfdi_type,
    CASE cfdi_type
        WHEN 'P' THEN 'Complemento de pago: cobra una venta ya registrada'
        WHEN 'N' THEN 'Recibo de nómina: no es una venta'
        WHEN 'T' THEN 'Traslado de mercancía: no es una venta'
        ELSE 'Tipo de comprobante no reconocido'
    END AS exclusion_reason
FROM stg.pos_sales
WHERE cfdi_type NOT IN ('I', 'E');
