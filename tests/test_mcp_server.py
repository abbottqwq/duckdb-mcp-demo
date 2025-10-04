import pytest

from duckdb_mcp.server import get_status_summary, render_orders_markdown


def test_duckdb_search_orders_returns_markdown() -> None:
    result = render_orders_markdown(status="shipped", limit=5)
    assert "Returned" in result
    assert "customer" in result
    assert "shipped" in result


def test_duckdb_search_orders_limit_validation() -> None:
    with pytest.raises(ValueError):
        render_orders_markdown(limit=0)


def test_duckdb_status_summary() -> None:
    summary = get_status_summary()
    assert isinstance(summary, list)
    assert any(item.get("status") == "shipped" for item in summary)
