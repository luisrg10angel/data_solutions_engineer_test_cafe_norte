# Respuestas de negocio — CaféNorte

Generado por `python -m cafenorte`. Fecha de corte: 2026-03-31. Últimos 6 meses: 2025-10-01 a 2026-03-31. Último trimestre: 2026-01-01 a 2026-03-31. Último año: 2025-04-01 a 2026-03-31.

## P1. Top 10 SKUs por rotación de inventario (últimos 6 meses)

| posicion | sku_pos  | sku_erp           | producto                 | categoria       | origen_mapeo_pos | tiendas_con_inventario | unidades_netas_vendidas | stock_promedio_unidades | rotacion_6m | dias_de_inventario |
|----------|----------|-------------------|--------------------------|-----------------|------------------|------------------------|-------------------------|-------------------------|-------------|--------------------|
| 1        | CN-00049 | ERP-PROV-MX-049-A | Mocha Bebidas            | bebidas         | explicit         | 19                     | 347                     | 742.5                   | 0.4674      | 389                |
| 2        | CN-00068 | ERP-PROV-MX-068-C | Croissant Panaderia      | panaderia       | explicit         | 18                     | 315                     | 710.3                   | 0.4435      | 410                |
| 3        | CN-00015 | ERP-PROV-MX-015-D | Especial Cafe Molido     | cafe_molido     | explicit         | 17                     | 296                     | 684.1                   | 0.4327      | 421                |
| 4        | CN-00067 | ERP-PROV-MX-067-C | Premium Cafe Molido      | cafe_molido     | explicit         | 18                     | 311                     | 720.8                   | 0.4314      | 422                |
| 5        | CN-00036 | ERP-PROV-MX-036-A | Gourmet Cafe Grano       | cafe_grano      | inferred         | 17                     | 292                     | 684.5                   | 0.4266      | 427                |
| 6        | CN-00047 | ERP-PROV-MX-047-B | Filtros Mercancia        | mercancia       | explicit         | 18                     | 302                     | 713.3                   | 0.4234      | 430                |
| 7        | CN-00069 | ERP-PROV-MX-069-C | Estándar Cafe Grano      | cafe_grano      | explicit         | 18                     | 298                     | 719.1                   | 0.4144      | 439                |
| 8        | CN-00053 | ERP-PROV-MX-053-A | Sándwich Comida Caliente | comida_caliente | explicit         | 17                     | 272                     | 665.0                   | 0.4090      | 445                |
| 9        | CN-00012 | ERP-PROV-MX-012-B | Sándwich Comida Caliente | comida_caliente | explicit         | 13                     | 214                     | 525.9                   | 0.4069      | 447                |
| 10       | CN-00052 | ERP-PROV-MX-052-C | Americano Cafe Molido    | cafe_molido     | explicit         | 19                     | 302                     | 744.0                   | 0.4059      | 448                |

## P2. Tiendas con quiebres de stock de más de 3 días consecutivos (último trimestre)

| tienda | ciudad  | episodios | skus_afectados | max_dias_consecutivos |
|--------|---------|-----------|----------------|-----------------------|
| T015   | Reynosa | 1         | 1              | 4                     |
| T023   | Cancún  | 1         | 1              | 4                     |
| T038   | Cancún  | 1         | 1              | 4                     |

## P2. Episodios de quiebre

| tienda | ciudad  | sku_erp           | producto                | inicio     | fin        | dias_consecutivos |
|--------|---------|-------------------|-------------------------|------------|------------|-------------------|
| T015   | Reynosa | ERP-PROV-MX-014-D | Descafeinado Cafe Grano | 2026-02-09 | 2026-02-12 | 4                 |
| T023   | Cancún  | ERP-PROV-MX-046-A | Termo Mercancia         | 2026-01-25 | 2026-01-28 | 4                 |
| T038   | Cancún  | ERP-PROV-MX-040-A | Chocolate Bebidas       | 2026-03-18 | 2026-03-21 | 4                 |

## P2. Casos dudosos: solo serían quiebres si 'N/A' significara cero

| tienda | ciudad | sku_erp           | producto       | inicio     | fin        | dias_si_na_fuera_cero | dias_con_na |
|--------|--------|-------------------|----------------|------------|------------|-----------------------|-------------|
| T016   | CDMX   | ERP-PROV-MX-020-C | Taza Mercancia | 2026-02-07 | 2026-02-10 | 4                     | 2           |

## P3. Crecimiento mes a mes de la venta neta por canal (último año, MXN)

| mes     | venta_fisico_mxn | mom_fisico_pct | venta_ecommerce_mxn | mom_ecommerce_pct | participacion_ecommerce_pct |
|---------|------------------|----------------|---------------------|-------------------|-----------------------------|
| 2025-04 | 1,532,102.35     | -4.2           | 383,213.08          | n/d               | 20.0                        |
| 2025-05 | 1,639,657.50     | 7.0            | 365,088.20          | -4.7              | 18.2                        |
| 2025-06 | 1,577,691.00     | -3.8           | 339,352.27          | -7.0              | 17.7                        |
| 2025-07 | 1,644,239.29     | 4.2            | 350,578.49          | 3.3               | 17.6                        |
| 2025-08 | 1,642,587.46     | -0.1           | 343,799.79          | -1.9              | 17.3                        |
| 2025-09 | 1,563,129.38     | -4.8           | 345,453.79          | 0.5               | 18.1                        |
| 2025-10 | 1,648,071.37     | 5.4            | 376,497.18          | 9.0               | 18.6                        |
| 2025-11 | 1,544,897.09     | -6.3           | 359,337.61          | -4.6              | 18.9                        |
| 2025-12 | 1,648,254.78     | 6.7            | 346,649.16          | -3.5              | 17.4                        |
| 2026-01 | 1,553,376.66     | -5.8           | 344,899.14          | -0.5              | 18.2                        |
| 2026-02 | 1,434,264.57     | -7.7           | 323,250.56          | -6.3              | 18.4                        |
| 2026-03 | 1,543,956.27     | 7.6            | 350,763.45          | 8.5               | 18.5                        |

## P4. Productos con margen negativo

| sku_pos  | sku_erp           | producto                 | origen_mapeo_pos | tiendas_con_margen_negativo | tiendas_que_lo_venden | negativo_en_ecommerce | precio_promedio_mxn | costo_promedio_mxn | venta_neta_mxn | margen_mxn  | margen_pct |
|----------|-------------------|--------------------------|------------------|-----------------------------|-----------------------|-----------------------|---------------------|--------------------|----------------|-------------|------------|
| CN-00015 | ERP-PROV-MX-015-D | Especial Cafe Molido     | explicit         | 40                          | 40                    | no                    | 362.62              | 474.76             | 684,628.06     | -211,718.58 | -30.9      |
| CN-00002 | ERP-PROV-MX-002-B | Sándwich Comida Caliente | explicit         | 40                          | 40                    | no                    | 131.74              | 169.02             | 228,704.06     | -64,722.88  | -28.3      |
| CN-00001 | ERP-PROV-MX-001-A | Sándwich Comida Caliente | inferred         | 40                          | 40                    | no                    | 74.6                | 84.17              | 127,412.55     | -16,350.21  | -12.8      |

## Calidad de datos: qué se encontró y cómo se trató

| hallazgo                                                                           | filas  | tratamiento                                                                         |
|------------------------------------------------------------------------------------|--------|-------------------------------------------------------------------------------------|
| Devoluciones del POS (comprobante E)                                               | 3,079  | Restan unidades y venta (venta neta = I - E)                                        |
| Comprobantes del POS que no son venta (P pago, N nómina, T traslado)               | 893    | Excluidos; quedan en core.audit_excluded_pos_lines con su motivo                    |
| Productos cuyo SKU del POS no tiene mapeo explícito en el ERP                      | 10     | Vinculados por el número de producto compartido (origen = inferred)                 |
| Productos de Shopify cuyo handle no tiene mapeo explícito en el ERP                | 6      | Vinculados por el número de producto compartido (origen = inferred)                 |
| Órdenes de Shopify en USD o EUR                                                    | 3,005  | Convertidas a MXN con el tipo de cambio de la fecha de la orden                     |
| Días con EUR exactamente en 22.0000 (posible tope en la fuente)                    | 63     | Se usan tal cual; se reporta para validar con el cliente                            |
| Snapshots de inventario con stock 'N/A'                                            | 4,417  | Stock desconocido (NULL): no cuenta como quiebre ni entra al promedio               |
| Ventas físicas de los últimos 6 meses en pares tienda-SKU sin inventario en el ERP | 15,330 | Fuera del cálculo de rotación (P1) para comparar ventas y stock de los mismos pares |

Cada vista tiene su CSV completo en esta carpeta (incluye el ranking y el detalle por tienda).
