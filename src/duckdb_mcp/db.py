"""Utility helpers for preparing and querying the DuckDB database."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable

import duckdb

PACKAGE_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_ROOT.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "example.duckdb"
CSV_PATH = DATA_DIR / "sample_orders.csv"


def ensure_example_data() -> None:
    """Create the DuckDB database (and example table) if it does not already exist."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not CSV_PATH.exists():
        raise FileNotFoundError(
            "Missing sample data at 'data/sample_orders.csv'. Did you accidentally delete it?"
        )

    with duckdb.connect(str(DB_PATH)) as conn:
        conn.execute(
            """
            CREATE OR REPLACE TABLE orders AS
            SELECT * FROM read_csv_auto(?, header=True, timestampformat='%Y-%m-%d')
            """,
            [str(CSV_PATH)],
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_orders_customer ON orders(customer)"
        )


def run_sql(
    query: str, parameters: Iterable[Any] | None = None
) -> list[dict[str, Any]]:
    """Execute a SQL query and return the result rows as dictionaries."""
    ensure_example_data()

    with duckdb.connect(str(DB_PATH), read_only=False) as conn:
        cursor = conn.cursor()
        if parameters is None:
            parameters = []
        cursor.execute(query, list(parameters))
        description = cursor.description or []
        columns = [col[0] for col in description]
        rows = cursor.fetchall()

    return [dict(zip(columns, row, strict=True)) for row in rows]


def list_tables() -> list[str]:
    """Return all table names in the database."""
    ensure_example_data()

    with duckdb.connect(str(DB_PATH), read_only=True) as conn:
        rows = conn.execute("SHOW TABLES").fetchall()

    return [row[0] for row in rows]


def describe_table(table_name: str) -> list[dict[str, Any]]:
    """Return column metadata (name and type) for the requested table."""
    ensure_example_data()

    if '"' in table_name:
        raise ValueError("Table names containing double quotes are not supported.")

    quoted_name = f'"{table_name}"'

    with duckdb.connect(str(DB_PATH), read_only=True) as conn:
        rows = conn.execute(f"DESCRIBE {quoted_name}").fetchall()

    columns = ["column", "type", "null", "key", "default", "extra"]
    return [dict(zip(columns, row, strict=True)) for row in rows]


def search_orders(
    *,
    customer: str | None = None,
    status: str | None = None,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Return filtered rows from the orders table."""

    ensure_example_data()

    if limit <= 0 or limit > 200:
        raise ValueError("limit must be between 1 and 200")

    query = "SELECT order_id, customer, status, total, order_date FROM orders"
    filters: list[str] = []
    parameters: list[Any] = []

    if customer:
        filters.append("LOWER(customer) = LOWER(?)")
        parameters.append(customer)

    if status:
        filters.append("LOWER(status) = LOWER(?)")
        parameters.append(status)

    if filters:
        query += " WHERE " + " AND ".join(filters)

    query += " ORDER BY order_date DESC, order_id DESC LIMIT ?"
    parameters.append(limit)

    return run_sql(query, parameters)


def order_status_counts() -> list[dict[str, Any]]:
    """Return the count of orders by status."""

    ensure_example_data()
    query = (
        "SELECT status, COUNT(*) AS count "
        "FROM orders "
        "GROUP BY status "
        "ORDER BY count DESC"
    )
    return run_sql(query)


__all__ = [
    "CSV_PATH",
    "DATA_DIR",
    "PROJECT_ROOT",
    "DB_PATH",
    "describe_table",
    "ensure_example_data",
    "list_tables",
    "order_status_counts",
    "run_sql",
    "search_orders",
]
