"""SentinelSQL MCP Server — Safe Read-Only PostgreSQL MCP tools.

Compatible with Claude Desktop, Cursor, and Google Antigravity via stdio transport.
Reuses SentinelSQL core (`sqlglot` AST guardrails, `asyncpg` read-only pool, auto schema introspector).

Usage:
    DATABASE_URL=postgresql://read_only_user:pass@host:5432/postgres python -m apps.mcp_server.server
"""

from __future__ import annotations

import os
from typing import Any

from core.db import execute_readonly_query, init_db_pool
from core.guardrails import SQLGuardrailError, validate_and_sanitize_sql
from core.introspector import introspect_postgres_schema


async def _ensure_pool() -> None:
    dsn = os.getenv("DATABASE_URL", "").strip()
    if not dsn:
        raise RuntimeError("DATABASE_URL environment variable is required for SentinelSQL MCP Server.")
    await init_db_pool(dsn)


async def tool_list_schema(schema_name: str = "public") -> dict[str, Any]:
    """Return auto-introspected tables, columns, PKs, and FKs (read-only metadata)."""
    await _ensure_pool()
    schema_text = await introspect_postgres_schema(schema_name=schema_name)
    return {"schema": schema_name, "metadata": schema_text}


def tool_validate_sql(sql: str, max_rows: int = 100) -> dict[str, Any]:
    """Dry-run validate SQL via SentinelSQL sqlglot PostgreSQL AST guardrails."""
    try:
        sanitized = validate_and_sanitize_sql(sql, max_rows=max_rows)
        return {"is_safe": True, "sanitized_sql": sanitized, "error": None}
    except SQLGuardrailError as exc:
        return {"is_safe": False, "sanitized_sql": None, "error": str(exc)}


async def tool_query_readonly(
    sql: str,
    max_rows: int = 100,
    timeout_ms: int = 5000,
) -> dict[str, Any]:
    """Validate SQL strictly with sqlglot AST, then execute inside a read-only timed transaction."""
    sanitized = validate_and_sanitize_sql(sql, max_rows=max_rows)
    await _ensure_pool()
    rows = await execute_readonly_query(sql=sanitized, timeout_ms=timeout_ms)
    return {
        "is_safe": True,
        "executed_sql": sanitized,
        "row_count": len(rows),
        "rows": rows,
    }


def create_mcp_server():
    """Build and configure the FastMCP server instance with SentinelSQL read-only tools."""
    from mcp.server.fastmcp import FastMCP  # type: ignore[import-not-found]

    mcp = FastMCP("sentinelsql-mcp")

    @mcp.tool()
    async def list_schema(schema_name: str = "public") -> dict[str, Any]:
        """Inspect PostgreSQL tables, columns, primary keys, and foreign keys."""
        return await tool_list_schema(schema_name=schema_name)

    @mcp.tool()
    def validate_sql(sql: str, max_rows: int = 100) -> dict[str, Any]:
        """Check whether a PostgreSQL query passes SentinelSQL read-only AST guardrails."""
        return tool_validate_sql(sql=sql, max_rows=max_rows)

    @mcp.tool()
    async def query_readonly(
        sql: str,
        max_rows: int = 100,
        timeout_ms: int = 5000,
    ) -> dict[str, Any]:
        """Execute a single read-only SELECT/WITH query against PostgreSQL safely."""
        return await tool_query_readonly(sql=sql, max_rows=max_rows, timeout_ms=timeout_ms)

    return mcp


def main() -> None:
    """CLI entrypoint for stdio MCP transport."""
    server = create_mcp_server()
    server.run()


if __name__ == "__main__":
    main()
