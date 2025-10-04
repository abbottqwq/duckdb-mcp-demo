from duckdb_mcp.db import ensure_example_data, list_tables, run_sql


def test_orders_table_seeded() -> None:
    ensure_example_data()
    tables = list_tables()
    assert "orders" in tables


def test_sample_query_returns_rows() -> None:
    ensure_example_data()
    rows = run_sql("SELECT customer, status FROM orders WHERE status = 'shipped'")
    assert rows, "Expected at least one shipped order in sample data"
    for row in rows:
        assert set(row.keys()) == {"customer", "status"}
