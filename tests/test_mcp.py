"""Unit tests for SentinelSQL MCP Server tool wrappers."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from apps.mcp_server.server import tool_list_schema, tool_query_readonly, tool_validate_sql
from core.guardrails import SQLGuardrailError


def test_mcp_validate_sql_allows_select_and_adds_limit():
    res = tool_validate_sql("SELECT site_code FROM sites_inventory", max_rows=25)
    assert res["is_safe"] is True
    assert res["error"] is None
    assert "LIMIT 25" in res["sanitized_sql"]


def test_mcp_validate_sql_blocks_write_cte():
    res = tool_validate_sql("WITH x AS (DELETE FROM incident_tickets RETURNING *) SELECT * FROM x")
    assert res["is_safe"] is False
    assert res["sanitized_sql"] is None
    assert res["error"]


def test_mcp_query_readonly_executes_sanitized_sql():
    with (
        patch("apps.mcp_server.server._ensure_pool", new=AsyncMock()),
        patch(
            "apps.mcp_server.server.execute_readonly_query",
            new=AsyncMock(return_value=[{"site_code": "JKT-001"}]),
        ) as mock_exec,
    ):
        res = asyncio.run(tool_query_readonly("SELECT site_code FROM sites_inventory", max_rows=10, timeout_ms=3000))

    assert res["is_safe"] is True
    assert res["row_count"] == 1
    assert "LIMIT 10" in res["executed_sql"]
    mock_exec.assert_awaited_once()


def test_mcp_query_readonly_rejects_drop_before_db():
    with patch("apps.mcp_server.server._ensure_pool", new=AsyncMock()) as mock_pool:
        with pytest.raises(SQLGuardrailError):
            asyncio.run(tool_query_readonly("DROP TABLE sites_inventory"))
        mock_pool.assert_not_awaited()


def test_mcp_list_schema_returns_introspected_metadata():
    with (
        patch("apps.mcp_server.server._ensure_pool", new=AsyncMock()),
        patch(
            "apps.mcp_server.server.introspect_postgres_schema",
            new=AsyncMock(return_value="1. sites_inventory\n   - site_code: text (PK)"),
        ),
    ):
        res = asyncio.run(tool_list_schema("public"))

    assert res["schema"] == "public"
    assert "sites_inventory" in res["metadata"]
