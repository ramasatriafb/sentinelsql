"""Unit tests for FinOps token-saving modules (TTL cache, 0-token formatter, shortcuts)."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, patch

from apps.telcopulse.shortcuts import SHORTCUTS
from core.cache import TTLQueryCache
from core.engine import run_sentinel_pipeline
from core.formatter import format_rows_zero_token, needs_llm_synthesis
from core.guardrails import validate_and_sanitize_sql
from core.schemas import SQLGeneration, Telemetry


def test_ttl_cache_hit_and_miss():
    cache = TTLQueryCache(ttl_seconds=60, max_size=2)
    k1 = cache.make_key("Top 3 Vendors?")
    k2 = cache.make_key("  top 3   vendors? ")
    assert k1 == k2

    assert cache.get(k1) is None
    cache.set(k1, {"answer": "ok"})
    assert cache.get(k1) == {"answer": "ok"}


def test_zero_token_formatter():
    rows = [{"vendor": "Ericsson", "total_downtime_minutes": 7140, "rate": 99.5}]
    out = format_rows_zero_token(rows)
    assert "Ericsson" in out
    assert "7,140" in out
    assert "99.50" in out


def test_needs_llm_synthesis_only_for_analytical_questions():
    assert needs_llm_synthesis("Which vendors have the highest downtime?", row_count=4) is False
    assert needs_llm_synthesis("Explain why Ericsson has high downtime", row_count=4) is True
    assert needs_llm_synthesis("Kenapa latency Surabaya tinggi?", row_count=3) is True
    assert needs_llm_synthesis("Explain all rows", row_count=50) is False


def test_all_telegram_shortcuts_pass_ast_guardrails():
    assert set(SHORTCUTS.keys()) == {"/vendors", "/sla", "/tickets", "/odp"}
    for cmd, sc in SHORTCUTS.items():
        sanitized = validate_and_sanitize_sql(sc.sql, max_rows=100)
        assert "LIMIT" in sanitized.upper(), f"{cmd} missing LIMIT"


def test_formatter_escapes_telegram_markdown_chars():
    rows = [{"site_code": "SBY_042*", "notes": "check [port] `eth0`"}]
    out = format_rows_zero_token(rows)
    assert "site\\_code" in out
    assert "SBY\\_042\\*" in out
    assert "\\[port]" in out
    assert "\\`eth0\\`" in out


def test_cache_scope_distinguishes_same_length_schemas():
    import hashlib

    s1 = "table_alpha(id)"
    s2 = "table_bravo(id)"
    assert len(s1) == len(s2)
    h1 = hashlib.sha256(s1.encode("utf-8")).hexdigest()[:16]
    h2 = hashlib.sha256(s2.encode("utf-8")).hexdigest()[:16]
    k1 = TTLQueryCache.make_key("count rows", scope=f"gemini:{h1}")
    k2 = TTLQueryCache.make_key("count rows", scope=f"gemini:{h2}")
    assert k1 != k2


def test_pipeline_uses_zero_token_formatter_and_cache():
    gen = SQLGeneration(sql_query="SELECT vendor FROM sites_inventory LIMIT 2", explanation="ok", is_safe=True)
    tel = Telemetry(latency_ms=40.0, input_tokens=100, output_tokens=20, total_tokens=120, model_name="gemini-3.5-flash-lite")

    with (
        patch("core.engine.generate_sql_with_gemini", return_value=(gen, tel)) as mock_gen,
        patch("core.engine.execute_readonly_query", new=AsyncMock(return_value=[{"vendor": "Ericsson"}])),
        patch("core.engine.synthesize_answer_with_gemini") as mock_synth,
    ):
        r1 = asyncio.run(
            run_sentinel_pipeline(
                question="Unique cache test vendors list",
                schema_context="sites_inventory(vendor)",
                api_key="test-key",
            )
        )
        r2 = asyncio.run(
            run_sentinel_pipeline(
                question="unique cache test vendors list",
                schema_context="sites_inventory(vendor)",
                api_key="test-key",
            )
        )

    assert mock_gen.call_count == 1
    assert mock_synth.call_count == 0
    assert r1.telemetry.total_tokens == 120
    assert r2.telemetry.total_tokens == 0
    assert r2.telemetry.model_name == "cache-hit"
