"""Locate the source files and load them into the `raw` schema without transforming them."""

import zipfile
from pathlib import Path

import duckdb

SOURCE_FILES = ("sales.csv", "inventory.json", "ecommerce_orders.parquet", "exchange_rates.csv")

# The ERP export is a single 31 MB JSON object; DuckDB rejects objects above 16 MB by default.
JSON_MAX_OBJECT_BYTES = 256 * 1024 * 1024

# Declared up front so that a change in the ERP export fails here, not three joins later.
# Stock is read as text because the ERP mixes integers with the string 'N/A'.
ERP_DOCUMENT_COLUMNS = """{
    metadata: 'STRUCT(generado VARCHAR, fuente VARCHAR, descripcion VARCHAR)',
    tiendas_info: 'STRUCT(tienda_id VARCHAR, ciudad VARCHAR, region VARCHAR, timezone VARCHAR)[]',
    sku_mappings: 'STRUCT(sku_pos VARCHAR, sku_erp VARCHAR, handle VARCHAR)[]',
    catalogo: 'STRUCT(productos STRUCT(sku_erp VARCHAR, nombre VARCHAR, categoria VARCHAR,
        cost_history STRUCT(fecha_vigencia VARCHAR, costo_mxn DOUBLE, proveedor VARCHAR)[])[])',
    snapshots: 'STRUCT(fecha VARCHAR, tienda_id VARCHAR, sku_erp VARCHAR, cantidad_en_stock VARCHAR)[]'
}"""

# Customer name, email, RFC and address are not loaded: no question needs them, and keeping
# personal data out of the warehouse is simpler and safer than protecting it there.
SHOPIFY_COLUMNS = ("order_id", "fecha", "product_handle", "cantidad", "amount", "currency")


def ensure_source_files(data_dir: Path) -> None:
    """Extract the expected files from a .zip in `data_dir` if they are not there yet."""
    missing = _missing_files(data_dir)
    for archive in sorted(data_dir.glob("*.zip")):
        if not missing:
            break
        with zipfile.ZipFile(archive) as zf:
            for member in zf.infolist():
                name = Path(member.filename).name
                if name in missing:
                    (data_dir / name).write_bytes(zf.read(member))
        missing = _missing_files(data_dir)
    if missing:
        raise FileNotFoundError(
            f"Faltan {', '.join(missing)} en {data_dir}. "
            "Copia ahí datos_cafenorte.zip o los archivos sueltos."
        )


def load_raw(con: duckdb.DuckDBPyConnection, data_dir: Path) -> None:
    def source(name: str) -> str:
        return "'" + (data_dir / name).resolve().as_posix().replace("'", "''") + "'"

    con.execute("CREATE SCHEMA IF NOT EXISTS raw")
    con.execute(f"""
        CREATE OR REPLACE TABLE raw.pos_sales AS
        SELECT * FROM read_csv({source('sales.csv')}, header = true, all_varchar = true)
    """)
    con.execute(f"""
        CREATE OR REPLACE TABLE raw.fx_rates AS
        SELECT * FROM read_csv({source('exchange_rates.csv')}, header = true, all_varchar = true)
    """)
    con.execute(f"""
        CREATE OR REPLACE TABLE raw.shopify_orders AS
        SELECT {', '.join(SHOPIFY_COLUMNS)}
        FROM read_parquet({source('ecommerce_orders.parquet')})
    """)
    con.execute(f"""
        CREATE OR REPLACE TABLE raw.erp_document AS
        SELECT * FROM read_json(
            {source('inventory.json')},
            format = 'unstructured',
            maximum_object_size = {JSON_MAX_OBJECT_BYTES},
            columns = {ERP_DOCUMENT_COLUMNS}
        )
    """)


def _missing_files(data_dir: Path) -> list[str]:
    return [name for name in SOURCE_FILES if not (data_dir / name).is_file()]
