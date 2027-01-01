"""Automatic PostgreSQL schema introspector for domain-agnostic SentinelSQL usage.

Runs as a trusted internal helper (cached) so the LLM never queries information_schema directly.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from core.db import get_db_pool


_schema_cache: dict[str, str] = {}


def format_schema_metadata(
    columns_rows: list[dict[str, Any]],
    pk_rows: list[dict[str, Any]],
    fk_rows: list[dict[str, Any]],
) -> str:
    """Format introspected catalog rows into a concise LLM-friendly schema prompt."""
    tables: dict[str, list[str]] = defaultdict(list)
    pks: dict[str, set[str]] = defaultdict(set)
    fks: dict[tuple[str, str], str] = {}

    for row in pk_rows:
        pks[row["table_name"]].add(row["column_name"])

    for row in fk_rows:
        fks[(row["table_name"], row["column_name"])] = (
            f"{row['foreign_table_name']}.{row['foreign_column_name']}"
        )

    for row in columns_rows:
        tname = row["table_name"]
        cname = row["column_name"]
        dtype = row["data_type"]
        flags: list[str] = []
        if cname in pks[tname]:
            flags.append("PK")
        fk_target = fks.get((tname, cname))
        if fk_target:
            flags.append(f"FK -> {fk_target}")
        suffix = f" ({', '.join(flags)})" if flags else ""
        tables[tname].append(f"   - {cname}: {dtype}{suffix}")

    if not tables:
        return "PostgreSQL schema: (no tables found in target schema)."

    lines = ["PostgreSQL schema (auto-introspected read-only catalog):"]
    for idx, (tname, cols) in enumerate(sorted(tables.items()), start=1):
        lines.append(f"\n{idx}. {tname}")
        lines.extend(cols)
    return "\n".join(lines)


async def introspect_postgres_schema(
    schema_name: str = "public",
    force_refresh: bool = False,
) -> str:
    """Fetch and cache tables, columns, PKs, and FKs for any PostgreSQL database."""
    if not force_refresh and schema_name in _schema_cache:
        return _schema_cache[schema_name]

    pool = get_db_pool()
    if pool is None:
        raise RuntimeError("Database pool is not initialized; cannot introspect schema.")

    async with pool.acquire() as conn:
        columns_rows = [
            dict(r)
            for r in await conn.fetch(
                """
                SELECT table_name, column_name, data_type
                FROM information_schema.columns
                WHERE table_schema = $1
                ORDER BY table_name, ordinal_position
                """,
                schema_name,
            )
        ]
        pk_rows = [
            dict(r)
            for r in await conn.fetch(
                """
                SELECT tc.table_name, kcu.column_name
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu
                  ON tc.constraint_name = kcu.constraint_name
                 AND tc.table_schema = kcu.table_schema
                WHERE tc.constraint_type = 'PRIMARY KEY'
                  AND tc.table_schema = $1
                """,
                schema_name,
            )
        ]
        fk_rows = [
            dict(r)
            for r in await conn.fetch(
                """
                SELECT
                    tc.table_name,
                    kcu.column_name,
                    ccu.table_name AS foreign_table_name,
                    ccu.column_name AS foreign_column_name
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu
                  ON tc.constraint_name = kcu.constraint_name
                 AND tc.table_schema = kcu.table_schema
                JOIN information_schema.constraint_column_usage ccu
                  ON ccu.constraint_name = tc.constraint_name
                 AND ccu.table_schema = tc.table_schema
                WHERE tc.constraint_type = 'FOREIGN KEY'
                  AND tc.table_schema = $1
                """,
                schema_name,
            )
        ]

    formatted = format_schema_metadata(columns_rows, pk_rows, fk_rows)
    _schema_cache[schema_name] = formatted
    return formatted


def clear_schema_cache() -> None:
    """Clear the cached introspected schema metadata."""
    _schema_cache.clear()
