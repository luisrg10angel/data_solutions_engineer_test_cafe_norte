"""Publish the answer views as CSV files, a Markdown summary and console output."""

import csv
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

import duckdb


@dataclass(frozen=True)
class Section:
    title: str
    view: str
    in_summary: bool = True


SECTIONS = (
    Section("P1. Top 10 SKUs por rotación de inventario (últimos 6 meses)", "mart.p1_top10_rotacion"),
    Section("P1. Ranking completo de rotación", "mart.p1_rotacion_inventario", in_summary=False),
    Section(
        "P2. Tiendas con quiebres de stock de más de 3 días consecutivos (último trimestre)",
        "mart.p2_tiendas_con_quiebres",
    ),
    Section("P2. Episodios de quiebre", "mart.p2_episodios_quiebre"),
    Section(
        "P2. Casos dudosos: solo serían quiebres si 'N/A' significara cero",
        "mart.p2_quiebres_dudosos_por_na",
    ),
    Section(
        "P3. Crecimiento mes a mes de la venta neta por canal (último año, MXN)",
        "mart.p3_crecimiento_mensual_por_canal",
    ),
    Section(
        "P3. Serie mensual por canal, con crecimiento de la venta diaria promedio",
        "mart.p3_serie_mensual_por_canal",
        in_summary=False,
    ),
    Section("P4. Productos con margen negativo", "mart.p4_productos_margen_negativo"),
    Section("P4. Margen negativo por tienda", "mart.p4_margen_negativo_por_tienda", in_summary=False),
    Section("Calidad de datos: qué se encontró y cómo se trató", "mart.perfil_calidad_datos"),
)


@dataclass(frozen=True)
class Table:
    section: Section
    columns: list[str]
    rows: list[tuple]


@dataclass(frozen=True)
class Report:
    windows: dict
    tables: list[Table]


def collect(con: duckdb.DuckDBPyConnection) -> Report:
    cursor = con.execute("SELECT * FROM mart.analysis_windows")
    windows = dict(zip([column[0] for column in cursor.description], cursor.fetchone()))
    tables = []
    for section in SECTIONS:
        cursor = con.execute(f"SELECT * FROM {section.view}")
        tables.append(Table(section, [column[0] for column in cursor.description], cursor.fetchall()))
    return Report(windows, tables)


def write_outputs(report: Report, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    for table in report.tables:
        file_name = table.section.view.split(".", 1)[1] + ".csv"
        with open(output_dir / file_name, "w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(table.columns)
            writer.writerows(table.rows)

    lines = [
        "# Respuestas de negocio — CaféNorte",
        "",
        f"Generado por `python -m cafenorte`. {describe_windows(report.windows)}",
        "",
    ]
    for table in report.tables:
        if table.section.in_summary:
            lines += [f"## {table.section.title}", "", markdown_table(table.columns, table.rows), ""]
    lines.append("Cada vista tiene su CSV completo en esta carpeta (incluye el ranking y el detalle por tienda).")
    (output_dir / "respuestas.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def render_console(report: Report) -> str:
    parts = [describe_windows(report.windows)]
    for table in report.tables:
        if table.section.in_summary:
            parts += ["", table.section.title, markdown_table(table.columns, table.rows)]
    return "\n".join(parts)


def describe_windows(windows: dict) -> str:
    return (
        f"Fecha de corte: {windows['as_of_date']}. "
        f"Últimos 6 meses: {windows['last_6m_start']} a {windows['period_end']}. "
        f"Último trimestre: {windows['last_quarter_start']} a {windows['last_quarter_end']}. "
        f"Último año: {windows['last_12m_start']} a {windows['period_end']}."
    )


def markdown_table(columns: list[str], rows: list[tuple]) -> str:
    if not rows:
        return "_Sin filas._"
    cells = [[format_value(value) for value in row] for row in rows]
    widths = [max(len(column), *(len(row[i]) for row in cells)) for i, column in enumerate(columns)]

    def line(values: list[str]) -> str:
        return "| " + " | ".join(value.ljust(width) for value, width in zip(values, widths)) + " |"

    separator = "|" + "|".join("-" * (width + 2) for width in widths) + "|"
    return "\n".join([line(columns), separator, *(line(row) for row in cells)])


def format_value(value) -> str:
    if value is None:
        return "n/d"
    if isinstance(value, bool):
        return "sí" if value else "no"
    if isinstance(value, (int, float, Decimal)):
        return f"{value:,}"
    if isinstance(value, date):
        return value.isoformat()
    return str(value)
