"""FastMCP server exposing a DuckDB-backed analytics dataset."""

from __future__ import annotations

import asyncio
from typing import Any, Iterable

from fastmcp import FastMCP

from .db import (
    describe_table,
    ensure_example_data,
    list_tables,
    order_status_counts,
    search_orders,
)

mcp = FastMCP("DuckDB MCP Demo")


@mcp.tool(name="duckdb_list_tables")
def duckdb_list_tables() -> list[str]:
    """Return all available table names within the DuckDB database."""
    return list_tables()


@mcp.tool(name="duckdb_describe_table")
def duckdb_describe_table(table_name: str) -> list[dict[str, Any]]:
    """Return metadata (column names and types) for the requested table."""
    return describe_table(table_name)


def _rows_to_markdown(rows: Iterable[dict[str, Any]]) -> str:
    materialized = list(rows)
    if not materialized:
        return "No rows returned."

    headers = list(materialized[0].keys())
    header_line = " | ".join(headers)
    separator = " | ".join(["---"] * len(headers))
    data_lines = [" | ".join(str(row[h]) for h in headers) for row in materialized]
    table = "\n".join([header_line, separator, *data_lines])
    return f"Returned {len(materialized)} row(s):\n\n{table}"


def render_orders_markdown(
    *,
    customer: str | None = None,
    status: str | None = None,
    limit: int = 20,
) -> str:
    rows = search_orders(customer=customer, status=status, limit=limit)
    return _rows_to_markdown(rows)


def get_status_summary() -> list[dict[str, Any]]:
    return order_status_counts()


@mcp.tool(name="duckdb_search_orders")
def duckdb_search_orders(
    customer: str | None = None,
    status: str | None = None,
    limit: int = 20,
) -> str:
    """Return orders filtered by optional customer and status fields."""

    return render_orders_markdown(customer=customer, status=status, limit=limit)


@mcp.tool(name="duckdb_status_summary")
def duckdb_status_summary() -> list[dict[str, Any]]:
    """Return the count of orders grouped by status."""

    return get_status_summary()


async def _startup() -> None:
    ensure_example_data()


if __name__ == "__main__":
    asyncio.run(_startup())
    mcp.run()
