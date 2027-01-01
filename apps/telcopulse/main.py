"""FastAPI entrypoint for TelcoPulse AI (powered by SentinelSQL core v0.4.0)."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Request, status
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from apps.telcopulse.config import Settings, get_settings
from apps.telcopulse.domain_prompt import TELECOM_FEW_SHOT_EXAMPLES, TELECOM_SCHEMA_CONTEXT
from apps.telcopulse.telegram_handler import format_telegram_reply, send_telegram_message
from core.db import check_db_health, close_db_pool, init_db_pool
from core.engine import run_sentinel_pipeline
from core.guardrails import SQLGuardrailError
from core.logging_utils import configure_json_logging, new_request_id
from core.observability import record_pipeline_trace
from core.schemas import HealthResponse, QueryRequest, QueryResponse


logger = logging.getLogger(__name__)
limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    configure_json_logging(settings.log_level)
    if settings.database_url:
        try:
            await init_db_pool(settings.database_url)
            logger.info("PostgreSQL pool initialized.")
        except Exception as exc:
            logger.warning("Could not initialize DB pool on startup: %s", exc)
    yield
    await close_db_pool()


app = FastAPI(
    title="TelcoPulse AI (Powered by SentinelSQL)",
    description="Read-only telecom network analytics assistant built on the SentinelSQL guardrailed Text-to-SQL engine.",
    version="0.4.0",
    lifespan=lifespan,
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


@app.middleware("http")
async def attach_request_id(request: Request, call_next):
    rid = request.headers.get("X-Request-ID") or new_request_id()
    response = await call_next(request)
    response.headers["X-Request-ID"] = rid
    return response


async def _run_telcopulse_query(question: str, settings: Settings) -> QueryResponse:
    result = await run_sentinel_pipeline(
        question=question,
        schema_context=TELECOM_SCHEMA_CONTEXT,
        few_shot_examples=TELECOM_FEW_SHOT_EXAMPLES,
        api_key=settings.gemini_api_key,
        model_name=settings.gemini_model,
        max_result_rows=settings.max_result_rows,
        statement_timeout_ms=settings.db_statement_timeout_ms,
        max_sql_retries=1,
    )
    record_pipeline_trace(
        question=question,
        executed_sql=result.executed_sql,
        is_safe=result.is_safe,
        row_count=result.row_count,
        latency_ms=result.telemetry.latency_ms,
        input_tokens=result.telemetry.input_tokens,
        output_tokens=result.telemetry.output_tokens,
        model_name=result.telemetry.model_name,
        status="ok" if result.is_safe else "refused",
    )
    return result


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Check API and PostgreSQL database health."""
    db_ok = await check_db_health()
    return HealthResponse(
        status="ok" if db_ok else "degraded",
        database="connected" if db_ok else "disconnected",
        environment=settings.app_env,
    )


@app.post("/api/v1/query", response_model=QueryResponse, tags=["Analytics"])
@limiter.limit("10/minute")
async def query_analytics(
    request: Request,
    payload: QueryRequest,
    settings: Settings = Depends(get_settings),
) -> QueryResponse:
    """Convert a telecom question into safe read-only SQL via SentinelSQL."""
    try:
        return await _run_telcopulse_query(payload.question, settings)
    except SQLGuardrailError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Blocked by SentinelSQL guardrail: {exc}",
        ) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


@app.post("/api/v1/telegram/webhook", tags=["Telegram"])
@limiter.limit("30/minute")
async def telegram_webhook(
    request: Request,
    update: dict[str, Any],
    settings: Settings = Depends(get_settings),
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
) -> dict[str, str]:
    """Handle incoming Telegram Bot webhook updates."""
    if (
        settings.telegram_webhook_secret
        and x_telegram_bot_api_secret_token != settings.telegram_webhook_secret
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid Telegram webhook secret token.",
        )

    message = update.get("message") or {}
    chat_id = (message.get("chat") or {}).get("id")
    text = (message.get("text") or "").strip()

    if not chat_id or not text:
        return {"status": "ignored"}

    if text.startswith("/start"):
        await send_telegram_message(
            settings.telegram_bot_token,
            chat_id,
            "Halo! Saya *TelcoPulse AI* (didukung *SentinelSQL* read-only). Kirim pertanyaan jaringan, misalnya:\n"
            "_Vendor mana yang punya total downtime & SLA breach tertinggi?_",
        )
        return {"status": "ok"}

    try:
        result = await _run_telcopulse_query(text, settings)
        reply = format_telegram_reply(result)
    except SQLGuardrailError as exc:
        reply = f"*Blocked by SentinelSQL guardrail:*\n{exc}"
    except Exception as exc:
        logger.exception("Telegram webhook error")
        reply = f"*Error:* Unable to process query ({type(exc).__name__})."

    await send_telegram_message(settings.telegram_bot_token, chat_id, reply)
    return {"status": "ok"}
