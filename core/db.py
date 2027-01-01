"""Async PostgreSQL database layer with read-only transactions and timeouts."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

import asyncpg


_pool: asyncpg.Pool | None = None


def _serialize_value(value: Any) -> Any:
    """Convert non-JSON-native asyncpg values into serializable types."""
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return value


async def init_db_pool(database_url: str) -> asyncpg.Pool:
    """Initialize the global asyncpg connection pool."""
    global _pool
    if _pool is None:
        _pool = await asyncpg.create_pool(
            dsn=database_url,
            min_size=1,
            max_size=5,
            command_timeout=10,
        )
    return _pool


async def close_db_pool() -> None:
    """Gracefully close the global asyncpg connection pool."""
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None


def get_db_pool() -> asyncpg.Pool | None:
    """Return the active asyncpg pool, or None if not initialized."""
    return _pool


async def ensure_db_pool(database_url: str) -> asyncpg.Pool:
    """Return the active pool, or lazily reconnect if startup initialization failed."""
    if _pool is None:
        return await init_db_pool(database_url)
    return _pool


async def check_db_health(database_url: str | None = None) -> bool:
    """Verify database connectivity with a lightweight ping query."""
    global _pool
    if _pool is None and database_url:
        try:
            await init_db_pool(database_url)
        except Exception:
            return False
    if _pool is None:
        return False
    try:
        async with _pool.acquire() as conn:
            result = await conn.fetchval("SELECT 1;")
            return result == 1
    except Exception:
        return False


async def execute_readonly_query(
    sql: str,
    timeout_ms: int = 5000,
) -> list[dict[str, Any]]:
    """Execute a pre-validated SQL query inside a read-only timed transaction.

    Args:
        sql: Sanitized SELECT/WITH query from app.guardrails.
        timeout_ms: Strict PostgreSQL statement_timeout in milliseconds.

    Returns:
        List of row dictionaries with JSON-serializable values.
    """
    if _pool is None:
        raise RuntimeError("Database pool is not initialized. Check DATABASE_URL.")

    safe_timeout_ms = max(100, min(int(timeout_ms), 30000))

    async with _pool.acquire() as conn:
        async with conn.transaction(readonly=True):
            # PostgreSQL does not accept bind parameters inside SET LOCAL.
            await conn.execute(f"SET LOCAL statement_timeout = '{safe_timeout_ms}';")
            records = await conn.fetch(sql)

    return [
        {key: _serialize_value(val) for key, val in dict(record).items()}
        for record in records
    ]
