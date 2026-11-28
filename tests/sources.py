"""Builders for tiny source files with the same formats as the real CaféNorte exports."""

import csv
import json
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

import duckdb

AS_OF = date(2026, 3, 31)
SNAPSHOT_START = date(2025, 10, 1)

POS_COLUMNS = ["venta_id", "fecha_hora", "tienda_id", "sku", "cantidad", "monto", "moneda", "tipo_comprobante"]
FX_COLUMNS = ["fecha", "currency", "rate_to_mxn"]
ORDER_COLUMNS = {
    "order_id": "VARCHAR",
    "fecha": "VARCHAR",
    "product_handle": "VARCHAR",
    "cantidad": "BIGINT",
    "amount": "DOUBLE",
    "currency": "VARCHAR",
    "customer_name": "VARCHAR",
    "customer_email": "VARCHAR",
    "customer_rfc": "VARCHAR",
    "shipping_city": "VARCHAR",
    "shipping_address": "VARCHAR",
}


def store(store_id: str = "T001", city: str = "CDMX") -> dict:
    return {"tienda_id": store_id, "ciudad": city, "region": "centro", "timezone": "America/Mexico_City"}


def product(number: int, name: str, costs: list[tuple[str, float]], suffix: str = "A") -> dict:
    return {
        "sku_erp": f"ERP-PROV-MX-{number:03d}-{suffix}",
        "nombre": name,
        "categoria": "cafe_grano",
        "cost_history": [{"fecha_vigencia": day, "costo_mxn": cost, "proveedor": "Proveedor"} for day, cost in costs],
    }


def sale(sale_id: str, when: str, sku: str, quantity: int, amount: float, cfdi_type: str = "I", store_id: str = "T001") -> dict:
    return {
        "venta_id": sale_id,
        "fecha_hora": when,
        "tienda_id": store_id,
        "sku": sku,
        "cantidad": quantity,
        "monto": amount,
        "moneda": "MXN",
        "tipo_comprobante": cfdi_type,
    }


def order(order_id: str, when: str, handle: str, quantity: int, amount: float, currency: str = "MXN") -> dict:
    return {
        "order_id": order_id,
        "fecha": when,
        "product_handle": handle,
        "cantidad": quantity,
        "amount": amount,
        "currency": currency,
        "customer_name": "Cliente de Prueba",
        "customer_email": "cliente@example.com",
        "customer_rfc": "XAXX010101000",
        "shipping_city": "CDMX",
        "shipping_address": "Calle 1",
    }


def daily_stock(store_id: str, sku_erp: str, overrides: dict | None = None, default: int = 10) -> list[dict]:
    """One snapshot per day from SNAPSHOT_START to AS_OF; `overrides` maps a date to a value."""
    overrides = overrides or {}
    days = (AS_OF - SNAPSHOT_START).days + 1
    return [
        {
            "fecha": day.isoformat(),
            "tienda_id": store_id,
            "sku_erp": sku_erp,
            "cantidad_en_stock": overrides.get(day, default),
        }
        for day in (SNAPSHOT_START + timedelta(days=offset) for offset in range(days))
    ]


def zero_stock(first_day: date, days: int) -> dict:
    return {first_day + timedelta(days=offset): 0 for offset in range(days)}


@dataclass
class Sources:
    """Baseline: one store and two products. Product 1 has no row in the ERP mapping,
    product 2 is mapped explicitly. Every test changes only what it is about."""

    stores: list = field(default_factory=lambda: [store()])
    products: list = field(default_factory=lambda: [
        product(1, "Café Uno", [("2024-10-01", 10.0)]),
        product(2, "Taza Dos", [("2024-10-01", 20.0)], suffix="B"),
    ])
    mappings: list = field(default_factory=lambda: [
        {"sku_pos": "CN-00002", "sku_erp": "ERP-PROV-MX-002-B", "handle": "taza-dos-002"},
    ])
    snapshots: list = field(default_factory=lambda: (
        daily_stock("T001", "ERP-PROV-MX-001-A") + daily_stock("T001", "ERP-PROV-MX-002-B")
    ))
    sales: list = field(default_factory=lambda: [
        sale("V1", "2026-03-31 10:00:00", "CN-00001", 1, 15.0),
        sale("V2", "2026-03-31 11:00:00", "CN-00002", 1, 30.0),
    ])
    orders: list = field(default_factory=lambda: [
        order("SHOP-1", "2026-03-31 12:00:00", "taza-dos-002", 1, 30.0),
    ])
    fx: list = field(default_factory=lambda: [
        {"fecha": "2026-03-01", "currency": "USD", "rate_to_mxn": 18.0},
        {"fecha": "2026-03-01", "currency": "EUR", "rate_to_mxn": 20.0},
    ])

    def write(self, data_dir: Path) -> None:
        data_dir.mkdir(parents=True, exist_ok=True)
        _write_csv(data_dir / "sales.csv", POS_COLUMNS, self.sales)
        _write_csv(data_dir / "exchange_rates.csv", FX_COLUMNS, self.fx)
        document = {
            "metadata": {"generado": "2026-04-01T00:00:00", "fuente": "pruebas", "descripcion": "pruebas"},
            "tiendas_info": self.stores,
            "sku_mappings": self.mappings,
            "catalogo": {"productos": self.products},
            "snapshots": self.snapshots,
        }
        (data_dir / "inventory.json").write_text(json.dumps(document, ensure_ascii=False, indent=2), encoding="utf-8")
        _write_orders_parquet(data_dir / "ecommerce_orders.parquet", self.orders)


def _write_csv(path: Path, columns: list[str], rows: list[dict]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def _write_orders_parquet(path: Path, orders: list[dict]) -> None:
    con = duckdb.connect()
    try:
        con.execute("CREATE TABLE orders (" + ", ".join(f"{name} {kind}" for name, kind in ORDER_COLUMNS.items()) + ")")
        placeholders = ", ".join("?" for _ in ORDER_COLUMNS)
        con.executemany(f"INSERT INTO orders VALUES ({placeholders})", [[row[name] for name in ORDER_COLUMNS] for row in orders])
        con.table("orders").write_parquet(str(path))
    finally:
        con.close()
