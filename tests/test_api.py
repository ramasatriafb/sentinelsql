"""Unit tests for FastAPI endpoints, schema introspector, and SQL self-correction loop."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from apps.telcopulse.config import Settings, get_settings
from apps.telcopulse.main import app
from core.engine import run_sentinel_pipeline
from core.introspector import format_schema_metadata
from core.schemas import QueryResponse, SQLGeneration, Telemetry


client = TestClient(app)


def _mock_settings() -> Settings:
    return Settings(
        gemini_api_key="test-key",
        gemini_model="gemini-3.5-flash-lite",
        database_url="postgresql://dummy:dummy@localhost:5432/postgres",
        telegram_webhook_secret="super-secret-token",
        telegram_bot_token="fake-bot-token",
        app_env="test",
    )


def test_health_endpoint_sets_request_id_header():
    with patch("apps.telcopulse.main.check_db_health", new=AsyncMock(return_value=True)):
        app.dependency_overrides[get_settings] = _mock_settings
        try:
            res = client.get("/health")
        finally:
            app.dependency_overrides.clear()

    assert res.status_code == 200
    assert res.json() == {"status": "ok", "database": "connected", "environment": "test"}
    assert "x-request-id" in {k.lower() for k in res.headers.keys()}


def test_telegram_webhook_rejects_invalid_secret():
    app.dependency_overrides[get_settings] = _mock_settings
    try:
        res = client.post(
            "/api/v1/telegram/webhook",
            json={"message": {"chat": {"id": 123}, "text": "/start"}},
            headers={"X-Telegram-Bot-Api-Secret-Token": "wrong-secret"},
        )
    finally:
        app.dependency_overrides.clear()

    assert res.status_code == 403


def test_query_endpoint_returns_structured_response():
    mock_response = QueryResponse(
        question="Top vendor downtime?",
        answer="Ericsson is highest.",
        executed_sql="SELECT vendor FROM sites_inventory LIMIT 5",
        row_count=1,
        rows=[{"vendor": "Ericsson"}],
        is_safe=True,
        telemetry=Telemetry(
            latency_ms=120.5,
            input_tokens=100,
            output_tokens=20,
            total_tokens=120,
            model_name="gemini-3.5-flash-lite",
        ),
    )

    app.dependency_overrides[get_settings] = _mock_settings
    try:
        with patch("apps.telcopulse.main._run_telcopulse_query", new=AsyncMock(return_value=mock_response)):
            res = client.post("/api/v1/query", json={"question": "Top vendor downtime?"})
    finally:
        app.dependency_overrides.clear()

    assert res.status_code == 200
    body = res.json()
    assert body["is_safe"] is True
    assert body["row_count"] == 1
    assert body["telemetry"]["total_tokens"] == 120


def test_sql_self_correction_retry_succeeds_on_second_attempt():
    bad_gen = SQLGeneration(
        sql_query="SELECT wrong_col FROM sites_inventory LIMIT 5",
        explanation="Initial attempt",
        is_safe=True,
    )
    fixed_gen = SQLGeneration(
        sql_query="SELECT site_code FROM sites_inventory LIMIT 5",
        explanation="Fixed column name",
        is_safe=True,
    )
    tel = Telemetry(
        latency_ms=50.0,
        input_tokens=80,
        output_tokens=15,
        total_tokens=95,
        model_name="gemini-3.5-flash-lite",
    )

    with (
        patch(
            "core.engine.generate_sql_with_gemini",
            side_effect=[(bad_gen, tel), (fixed_gen, tel)],
        ) as mock_gen,
        patch(
            "core.engine.execute_readonly_query",
            new=AsyncMock(side_effect=[Exception('column "wrong_col" does not exist'), [{"site_code": "JKT-001"}]]),
        ) as mock_exec,
        patch(
            "core.engine.synthesize_answer_with_gemini",
            return_value=("Top site is JKT-001.", tel),
        ),
    ):
        result = asyncio.run(
            run_sentinel_pipeline(
                question="Show site codes",
                schema_context="sites_inventory(site_code)",
                api_key="test-key",
                max_sql_retries=1,
                use_cache=False,
            )
        )

    assert result.is_safe is True
    assert result.row_count == 1
    assert result.executed_sql == "SELECT site_code FROM sites_inventory LIMIT 5"
    assert mock_gen.call_count == 2
    assert mock_exec.call_count == 2
    # Zero-token deterministic formatter skips the 2nd LLM synthesis call.
    assert result.telemetry.total_tokens == 95 * 2


def test_format_schema_metadata_includes_pk_and_fk():
    text = format_schema_metadata(
        columns_rows=[
            {"table_name": "sites_inventory", "column_name": "site_code", "data_type": "text"},
            {"table_name": "incident_tickets", "column_name": "ticket_id", "data_type": "text"},
            {"table_name": "incident_tickets", "column_name": "site_code", "data_type": "text"},
        ],
        pk_rows=[
            {"table_name": "sites_inventory", "column_name": "site_code"},
            {"table_name": "incident_tickets", "column_name": "ticket_id"},
        ],
        fk_rows=[
            {
                "table_name": "incident_tickets",
                "column_name": "site_code",
                "foreign_table_name": "sites_inventory",
                "foreign_column_name": "site_code",
            }
        ],
    )
    assert "site_code: text (PK)" in text
    assert "FK -> sites_inventory.site_code" in text
