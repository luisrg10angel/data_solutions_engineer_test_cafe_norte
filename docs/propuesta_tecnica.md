# Propuesta técnica: plataforma de datos de CaféNorte en AWS

**Para:** Dirección General y Dirección de TI de CaféNorte · **Fecha:** noviembre de 2026

## 1. Resumen

Sus datos viven en tres sistemas (POS, ERP y Shopify) que usan códigos de producto, monedas y reglas distintas; por eso cada área reporta un número diferente. Un piloto con 18 meses de sus datos ya lo demuestra:

- Sumar el reporte del POS tal como sale **infla la venta ~9%**: mezcla devoluciones, complementos de pago y hasta recibos de nómina.
- **3 productos se venden por debajo de su costo en las 40 tiendas**: ≈ $293 mil MXN de margen negativo.
- 10 productos no tienen equivalencia entre el POS y el ERP.

Proponemos una plataforma que cada día reúne las tres fuentes, aplica **una sola definición por métrica** y publica tableros de ventas, margen, rotación y quiebres de stock. **Costo estimado: ≈ USD 108 al mes (54% del presupuesto)**, sin servidores que administrar.

## 2. Arquitectura

```mermaid
flowchart LR
    POS[POS 40 tiendas<br/>CSV diario] --> RAW
    ERP[ERP legacy<br/>JSON nocturno] --> RAW
    SHOP[Shopify API] --> ETL
    BANXICO[Banxico API<br/>tipo de cambio] --> ETL
    RAW[(S3 raw<br/>originales)] --> ETL[Lambda<br/>Python + DuckDB<br/>conciliación y controles]
    ETL --> CUR[(S3 curated<br/>Parquet)]
    CUR --> CAT[Glue Data Catalog] --> ATH[Athena] --> QS[Quick Sight<br/>tableros]
    SCHED[EventBridge Scheduler<br/>+ Step Functions] -.diario.-> ETL
    ETL -.falla.-> SNS[SNS: aviso por correo]
```

| Necesidad | Servicio | Por qué |
|---|---|---|
| Guardar originales y modelo | S3 (raw / curated en Parquet) | Centavos por GB; los originales permiten auditar y reprocesar |
| Limpiar y conciliar | Lambda con Python + DuckDB | Es el código del piloto, ya probado; megabytes por día caben en una función cobrada por segundo (Glue Spark o EMR están pensados para terabytes) |
| Programar y vigilar | EventBridge Scheduler, Step Functions, SNS | Reintentos y aviso si algo falla; casi gratis a este volumen (Airflow administrado costaría casi todo el presupuesto) |
| Consultar con SQL | Glue Data Catalog + Athena | Sin cuota fija: USD 5 por TB leído y aquí se leen GB (Redshift cobra capacidad aunque nadie consulte) |
| Tableros | Quick Sight, planes Author y Reader | BI nativo de AWS con permisos por usuario; datos en memoria refrescados una vez al día |
| Seguridad y costo | IAM, cifrado en S3, CloudTrail, AWS Budgets | Mínimo privilegio, auditoría y alertas al 50/75/90% del presupuesto |

**Decisiones clave.** *Región us-east-1:* Quick Sight no existe en la región de México (mx-central-1) y us-east-1 es la más barata; si se exigiera residencia en México, S3 y Athena sí están en mx-central-1 y solo los tableros quedarían en EE. UU. *Ingesta directa:* POS y ERP suben su archivo diario a S3 con credenciales de solo escritura, y Shopify y Banxico se leen por API; así se evitan un servidor SFTP administrado (~USD 219/mes) y un NAT Gateway (~USD 33/mes). *Privacidad:* nombre, correo, RFC y dirección de los clientes de Shopify no entran al modelo; ninguna métrica los necesita.

## 3. Costo mensual estimado

Supuestos: 40 tiendas (~5 mil líneas de POS al día), ~850 órdenes de Shopify al mes, un snapshot de inventario diario, una corrida diaria, 3 años de histórico (< 5 GB) y **2 autores + 15 lectores** de tableros. Precios públicos de us-east-1, noviembre de 2026.

| Concepto | Cálculo | USD/mes |
|---|---|---:|
| Quick Sight Authors | 2 × USD 24 | 48.00 |
| Quick Sight Readers | 15 × USD 3 | 45.00 |
| S3 | < 5 GB y solicitudes | 1.00 |
| Athena | ~100 GB leídos × USD 5/TB | 0.50 |
| Lambda, Step Functions, EventBridge, Glue Catalog | Dentro de la capa gratuita mensual | 0.00 |
| CloudWatch Logs, Secrets Manager, SNS | | 3.00 |
| Contingencia (~10%) | | 10.00 |
| **Total** | | **≈ 107.50** |

El costo depende casi solo de los usuarios de tableros: cada lector suma USD 3 y cada autor USD 24. Sumar a los 40 gerentes de tienda (+USD 120) rebasaría el tope, por eso se plantea en una segunda etapa. Quedan fuera a propósito los usuarios *Pro* o las preguntas en lenguaje natural de Quick Sight, que agregan **USD 250 fijos al mes por cuenta**.

## 4. Plan de implementación

| Fase | Semanas | Entrega | Valor para el negocio |
|---|---|---|---|
| 0. Acuerdos | 1 | Accesos, glosario de métricas firmado por las áreas, responsable del catálogo de SKUs | Un solo número, acordado antes de construir |
| 1. Ventas y margen | 3 | Carga diaria de las 4 fuentes, controles que detienen la carga si algo no cuadra, tablero de venta por canal y margen | Ver la venta real y los productos que pierden dinero |
| 2. Inventario | 2 | Rotación, días de inventario y quiebres por tienda, con alertas | Menos quiebres y menos sobreinventario |
| 3. Operación | 2 | Histórico completo, monitoreo, documentación, capacitación a TI | Autonomía de su equipo |

**Riesgos.** (1) *Catálogo incompleto:* el pipeline marca los vínculos inferidos y se detiene ante contradicciones; la corrección de fondo es en origen, con un responsable de CaféNorte. (2) *ERP sin API:* exportación programada en su servidor y alerta si el archivo no llega. (3) *Que cada área conserve su definición:* es el riesgo mayor y no es técnico; se atiende con el glosario de la fase 0.

## 5. Supuestos y preguntas antes de firmar

Supuestos: basta con actualización diaria; el tipo de cambio oficial es el FIX de Banxico; TI puede programar las exportaciones diarias del POS y del ERP.

1. ¿Cuántas personas usarán los tableros y cuántas necesitan crear reportes?
2. ¿Los montos del POS incluyen IVA? ¿Las tiendas de frontera aplican la tasa de 8%?
3. ¿Por qué el reporte de ventas del POS incluye comprobantes de pago, nómina y traslado?
4. ¿Quién mantiene el catálogo de SKUs y por qué 10 productos no tienen equivalencia entre sistemas?
5. ¿Desde qué inventario se surten las órdenes de Shopify? ¿Shopify registra devoluciones?
6. En el ERP, ¿"N/A" significa sin conteo, tienda cerrada o error? ¿El inventario usa las mismas unidades que la venta? La rotación observada equivale a más de un año de inventario, incluso en pan.
7. ¿La lista de tiendas del ERP (15 ciudades, incluidas Puebla, Mérida y Cancún) y sus regiones es la vigente?
8. ¿Existe algún requisito legal o de política para que los datos residan en México?
