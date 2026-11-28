# CaféNorte: pipeline analítico de ventas e inventario

Reto técnico *Data Solutions Engineer* de Tuxpas. El pipeline ingiere las tres fuentes de CaféNorte (POS, ERP legacy y Shopify) más el archivo de tipos de cambio, las concilia en un modelo estrella persistido en DuckDB y responde las cuatro preguntas de negocio. Antes de publicar respuestas corre 13 controles de calidad bloqueantes: si los datos no cuadran, se detiene en lugar de producir números incorrectos.

- Respuestas completas: [`output/respuestas.md`](output/respuestas.md) y un CSV por vista en [`output/`](output/)
- Propuesta técnica para el cliente (AWS): [`docs/propuesta_tecnica.md`](docs/propuesta_tecnica.md)
- Bitácora de uso de IA: [`AI_LOG.md`](AI_LOG.md)

## Cómo correrlo

Requiere Python 3.11 o superior. Los datos no se versionan porque incluyen datos personales de clientes: copia `datos_cafenorte.zip` en `data/raw/` y el pipeline extrae los cuatro archivos solo.

```bash
# con uv (usa el lockfile)
uv sync
uv run python -m cafenorte
uv run pytest

# con pip
python -m venv .venv
.venv\Scripts\activate            # Windows (en macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python -m cafenorte
python -m pytest
```

La corrida completa tarda ~2 segundos, imprime las respuestas en consola, persiste el modelo en `warehouse/cafenorte.duckdb` y regenera `output/`. Opciones: `--as-of AAAA-MM-DD` (fecha de corte), `--data-dir`, `--db` y `--output-dir`.

## Respuestas (fecha de corte: 2026-03-31)

Los datos terminan el 31-mar-2026, así que todas las ventanas se anclan ahí y no a la fecha actual. Con `CURRENT_DATE` las tres ventanas quedarían vacías. Por defecto, la fecha de corte es el último día con datos en las tres fuentes.

### P1. Top 10 SKUs por rotación de inventario (oct-2025 a mar-2026)

**Interpretación:** rotación = unidades netas vendidas (ventas − devoluciones) / inventario promedio diario. Solo canal físico: los snapshots son por tienda y Shopify no indica desde qué inventario surte. Solo entran pares tienda-SKU que tienen inventario en el ERP, porque el 54% de la venta física del periodo ocurre en pares que el ERP no inventaría. Mezclarlos inflaría la rotación de los SKUs con pocas tiendas: con el cálculo ingenuo, el top 10 coincide en apenas 2 de 10 SKUs.

| # | SKU POS | Producto | Rotación 6 m | Días de inventario |
|---|---|---|---:|---:|
| 1 | CN-00049 | Mocha Bebidas | 0.4674 | 389 |
| 2 | CN-00068 | Croissant Panaderia | 0.4435 | 410 |
| 3 | CN-00015 | Especial Cafe Molido | 0.4327 | 421 |
| 4 | CN-00067 | Premium Cafe Molido | 0.4314 | 422 |
| 5 | CN-00036 | Gourmet Cafe Grano *(mapeo inferido)* | 0.4266 | 427 |
| 6 | CN-00047 | Filtros Mercancia | 0.4234 | 430 |
| 7 | CN-00069 | Estándar Cafe Grano | 0.4144 | 439 |
| 8 | CN-00053 | Sándwich Comida Caliente | 0.4090 | 445 |
| 9 | CN-00012 | Sándwich Comida Caliente | 0.4069 | 447 |
| 10 | CN-00052 | Americano Cafe Molido | 0.4059 | 448 |

El #10 está **empatado** a cuatro decimales con CN-00005 Croissant Panaderia (0.4059). Los valores están muy concentrados, así que el orden fino depende de la metodología; con unidades brutas o tratando N/A como cero se mantienen 9 de 10. El hallazgo de negocio más fuerte es otro: **la rotación es muy baja en todo el catálogo** (más de un año de inventario, incluso en pan), lo que apunta a sobreinventario o a unidades distintas entre ERP y POS. Queda como pregunta para el cliente.

### P2. Tiendas con quiebres de stock de más de 3 días (ene a mar 2026)

**Interpretación:** quiebre = stock en cero. "Más de 3 días" = 4 o más días **consecutivos** en cero para un mismo SKU. `N/A` significa stock desconocido, no cero, así que corta la racha. La lectura alternativa ("más de 3 días en total") marca a las 40 tiendas y no ayuda a decidir nada.

| Tienda | Ciudad | Producto | Periodo | Días |
|---|---|---|---|---:|
| T015 | Reynosa | Descafeinado Cafe Grano (ERP-PROV-MX-014-D) | 09 a 12-feb-2026 | 4 |
| T023 | Cancún | Termo Mercancia (ERP-PROV-MX-046-A) | 25 a 28-ene-2026 | 4 |
| T038 | Cancún | Chocolate Bebidas (ERP-PROV-MX-040-A) | 18 a 21-mar-2026 | 4 |

**Caso dudoso, fuera de la respuesta:** T016 CDMX, Taza Mercancia, 07 a 10-feb, con stock `0, N/A, N/A, 0`. Solo sería quiebre si N/A significara cero; se reporta aparte para confirmarlo con el cliente.

### P3. Crecimiento mes a mes de la venta neta por canal (abr-2025 a mar-2026, MXN)

**Interpretación:** físico = ventas (comprobante I) − devoluciones (E). E-commerce = monto de Shopify convertido a MXN con el tipo de cambio del día. El MoM de abril de e-commerce queda vacío porque Shopify empieza en abril de 2025.

| Mes | Físico | MoM | E-commerce | MoM | % e-commerce |
|---|---:|---:|---:|---:|---:|
| 2025-04 | 1,532,102 | −4.2% | 383,213 | n/d | 20.0% |
| 2025-05 | 1,639,658 | +7.0% | 365,088 | −4.7% | 18.2% |
| 2025-06 | 1,577,691 | −3.8% | 339,352 | −7.0% | 17.7% |
| 2025-07 | 1,644,239 | +4.2% | 350,578 | +3.3% | 17.6% |
| 2025-08 | 1,642,587 | −0.1% | 343,800 | −1.9% | 17.3% |
| 2025-09 | 1,563,129 | −4.8% | 345,454 | +0.5% | 18.1% |
| 2025-10 | 1,648,071 | +5.4% | 376,497 | +9.0% | 18.6% |
| 2025-11 | 1,544,897 | −6.3% | 359,338 | −4.6% | 18.9% |
| 2025-12 | 1,648,255 | +6.7% | 346,649 | −3.5% | 17.4% |
| 2026-01 | 1,553,377 | −5.8% | 344,899 | −0.5% | 18.2% |
| 2026-02 | 1,434,265 | −7.7% | 323,251 | −6.3% | 18.4% |
| 2026-03 | 1,543,956 | +7.6% | 350,763 | +8.5% | 18.5% |

La subida y bajada mes a mes sigue sobre todo el número de días del mes (31/30/28). `output/p3_serie_mensual_por_canal.csv` incluye el crecimiento de la venta *diaria promedio*, que elimina ese efecto.

### P4. Productos con margen negativo y dónde ocurren (oct-2024 a mar-2026)

**Interpretación:** margen = venta neta − unidades netas × costo vigente en la fecha de cada venta (el ERP guarda un historial de costos con fecha de vigencia). La pregunta no da una ventana, así que se usa todo el historial.

| SKU POS | Producto | Precio prom. | Costo prom. | Margen (MXN) | Margen % | Tiendas |
|---|---|---:|---:|---:|---:|---|
| CN-00015 | Especial Cafe Molido | 362.62 | 474.76 | −211,718.58 | −30.9% | las 40 |
| CN-00002 | Sándwich Comida Caliente | 131.74 | 169.02 | −64,722.88 | −28.3% | las 40 |
| CN-00001 | Sándwich Comida Caliente *(mapeo inferido)* | 74.60 | 84.17 | −16,350.21 | −12.8% | las 40 |

Total: −$292,791.67 MXN. El 100% de las ventas de estos tres SKUs está bajo costo, en las 40 tiendas, y ningún otro SKU tiene una sola venta bajo costo: **es un problema de precio contra costo, no de tiendas**. Ningún producto pierde margen en e-commerce. El detalle por tienda está en `output/p4_margen_negativo_por_tienda.csv`. CN-00001 no tiene mapeo explícito entre POS y ERP: un pipeline que solo usara el mapeo oficial no lo detectaría.

## Decisiones de conciliación y supuestos

| # | Hallazgo en los datos | Decisión | Impacto si se ignora |
|---|---|---|---|
| 1 | Mapeo de SKUs incompleto: 5 SKUs del POS sin fila en el mapeo, 5 filas sin código ERP y 6 productos de Shopify sin handle mapeado | Se infiere el vínculo por el número de producto que comparten los tres sistemas (`CN-00015` = `ERP-PROV-MX-015-D` = `…-015`). La regla se cumple en los 60 mapeos explícitos; cada vínculo queda marcado `explicit` o `inferred`, y el pipeline se detiene si algún mapeo explícito la contradice | P4 pierde CN-00001, P1 pierde el #5 y ~30% de las órdenes online se quedan sin costo |
| 2 | El POS mezcla tipos de comprobante CFDI con montos positivos: I 82,518 · E 3,079 · P 451 · N 288 · T 154 | Venta neta = I − E. P (complemento de pago), N (nómina) y T (traslado) no son venta: se excluyen y quedan en `core.audit_excluded_pos_lines` | Venta física inflada 9.1% |
| 3 | Shopify registra cada orden en su moneda (MXN, USD, EUR) | Conversión a MXN con el tipo de cambio de la fecha de la orden (ASOF: si falta el día, se usa el último anterior) | E-commerce subestimado ~29% |
| 4 | 4,417 snapshots con stock `"N/A"` | N/A = desconocido (NULL): no cuenta como quiebre ni entra al promedio | P2 pasaría de 3 a 4 tiendas |
| 5 | El ERP inventaría 1,268 de los 2,800 pares tienda-SKU, pero el POS vende los 70 SKUs en las 40 tiendas | Rotación calculada solo sobre pares con ventas e inventario | Top 10 de rotación distinto (2 de 10 coinciden) |
| 6 | Costos con fecha de vigencia | Join point-in-time: costo vigente a la fecha de la venta | Márgenes imprecisos |
| 7 | Los datos terminan el 2026-03-31 | Fecha de corte = último día común a las tres fuentes, parametrizable | Ventanas vacías |
| 8 | POS en hora local de cada tienda (el perfil 7 a 21 h es igual en las 9 zonas horarias); Shopify sin zona horaria, con pico de 12 a 15 h | Ambas se tratan como hora local, sin convertir a UTC | Convertir Shopify como si fuera UTC crearía un "marzo 2025" fantasma sin tipo de cambio |
| 9 | Shopify incluye nombre, correo, RFC y dirección de clientes | No se cargan al modelo: ninguna pregunta los necesita | Riesgo de privacidad (LFPDPPP) |
| 10 | 23 nombres de producto se repiten entre SKUs (p. ej. "Termo Mercancia" = 6 SKUs) | Nunca se une por nombre | Productos mezclados |

Otros hallazgos que se reportan pero no cambian las respuestas: el EUR vale exactamente 22.0000 en 63 días (posible tope en la fuente); el maestro de tiendas del ERP no coincide con lo que describió el cliente (15 ciudades; Monterrey y Chihuahua etiquetadas "centro"; Ciudad Juárez con zona `America/Ojinaga`); Shopify no trae devoluciones; los montos no indican si incluyen IVA. Todo esto quedó como preguntas abiertas en la propuesta.

## Cómo está construido

```mermaid
flowchart LR
    SRC[data/raw<br/>CSV · JSON · Parquet] --> RAW[raw<br/>carga sin transformar]
    RAW --> STG[stg<br/>tipos y limpieza]
    STG --> CORE[core<br/>modelo estrella y conciliación]
    CORE --> QC{13 controles<br/>bloqueantes}
    QC -->|todo cuadra| MART[mart<br/>4 respuestas y perfil de calidad]
    QC -->|algo falla| STOP[se detiene sin publicar]
    MART --> OUT[output/ CSV y Markdown]
```

| Capa | Contenido |
|---|---|
| `raw` | Los archivos tal cual (sin los datos personales de Shopify) |
| `stg` | Una tabla por entidad fuente, con tipos correctos y códigos normalizados; no se descarta ninguna fila |
| `core` | `dim_product` (70 productos con su SKU de POS, código ERP, handle de Shopify y origen de cada vínculo) · `dim_store` (40) · `dim_product_cost` (historial de costos como intervalos de vigencia) · `fct_sales` (85,597 líneas de POS + 9,947 órdenes, en MXN y con costo) · `fct_inventory_daily` (230,776 snapshots) · `audit_excluded_pos_lines` (893) |
| `mart` | Ventanas de análisis, vistas `p1_` a `p4_` y `perfil_calidad_datos` |

Los controles bloqueantes ([`cafenorte/quality.py`](cafenorte/quality.py)) exigen, entre otras cosas, que toda venta tenga producto, costo y tipo de cambio; que cada línea del POS termine en ventas o en la auditoría de excluidas; que no haya llaves duplicadas; y que los únicos valores de stock no numéricos sean `N/A`.

### Por qué este stack

**Python + DuckDB + SQL + pytest.** DuckDB lee CSV, JSON anidado y Parquet de forma nativa, corre dentro del proceso sin infraestructura y persiste todo el modelo en un solo archivo. Con ~330 mil filas, la corrida completa tarda 2 segundos. Las transformaciones son archivos SQL por capa ([`cafenorte/sql/`](cafenorte/sql/)), fáciles de revisar y portables a Athena. Python solo orquesta, lee archivos y publica resultados. La propuesta productiva corre este mismo código dentro de AWS Lambda.

Descartados: PySpark o Glue Spark (pensados para terabytes, desproporcionados aquí); pandas puro (más código imperativo y tipos menos estrictos para el mismo resultado); dbt (buena opción para producción, pero agrega configuración sin valor dentro de este alcance; la evolución natural es dbt-duckdb y luego dbt-athena).

## Pruebas

19 pruebas, ~5 segundos:

- **Reglas de negocio** ([`tests/test_business_rules.py`](tests/test_business_rules.py)): cada prueba genera archivos fuente diminutos (CSV, JSON y Parquet) con una trampa conocida y corre el pipeline completo sobre ellos. Cubren devoluciones y comprobantes que no son venta, conversión de moneda con día faltante, rachas de quiebre (3 días no cuentan, N/A corta la racha, un episodio que cruza el inicio del trimestre cuenta completo), inferencia de mapeos, costo vigente por fecha, rotación solo con pares rastreados, mes sin historia, fecha de corte, ausencia de datos personales y que el pipeline se detenga ante datos que no puede conciliar.
- **Datos reales** ([`tests/test_real_data.py`](tests/test_real_data.py)): la venta neta de cada canal concilia al centavo con los archivos fuente; los 60 mapeos explícitos cumplen la regla del número compartido; y las 4 respuestas coinciden con un análisis exploratorio que se hizo antes y por separado, en PowerShell (ver AI_LOG). Si los datos no están en `data/raw/`, estas pruebas se omiten.

## Alcance

Prioricé lo que define si los números son correctos: conciliación, controles de calidad y pruebas. Lo que quedó fuera, y por qué:

- **Dashboard e infraestructura en AWS (IaC, orquestación):** se describen en la propuesta y no aportan a validar las respuestas.
- **Cargas incrementales:** reconstruir todo tarda 2 segundos con este volumen; en producción la carga sería incremental por fecha.
- **Separación de IVA y normalización a UTC:** los datos no traen impuestos ni zona horaria; quedaron documentadas como preguntas al cliente.
- **CI en GitHub Actions:** útil, pero opcional para esta entrega.

## Estructura

```
cafenorte/
  __main__.py          CLI: python -m cafenorte
  pipeline.py          orden de ejecución y control de calidad
  ingest.py            ubica/extrae los archivos y los carga a raw
  quality.py           controles bloqueantes
  report.py            publica CSV, Markdown y consola
  sql/stg|core|mart/   transformaciones por capa
tests/                 reglas con datos sintéticos + validación con datos reales
docs/                  propuesta técnica
output/                respuestas generadas
data/raw/              aquí van los datos (no se versionan)
```
