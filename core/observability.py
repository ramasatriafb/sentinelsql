"""Optional Langfuse observability hook (graceful no-op when unconfigured)."""

from __future__ import annotations

import logging
import os
from typing import Any


logger = logging.getLogger(__name__)


def _get_langfuse_client() -> Any | None:
    """Return a Langfuse client if keys & package are installed, else None."""
    public_key = os.getenv("LANGFUSE_PUBLIC_KEY", "").strip()
    secret_key = os.getenv("LANGFUSE_SECRET_KEY", "").strip()
    if not public_key or not secret_key:
        return None
    try:
        from langfuse import Langfuse  # type: ignore[import-not-found]

        return Langfuse(
            public_key=public_key,
            secret_key=secret_key,
            host=os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com"),
        )
    except Exception as exc:
        logger.debug("Langfuse disabled: %s", exc)
        return None


def record_pipeline_trace(
    *,
    question: str,
    executed_sql: str | None,
    is_safe: bool,
    row_count: int,
    latency_ms: float,
    input_tokens: int,
    output_tokens: int,
    model_name: str,
    status: str = "ok",
) -> None:
    """Emit a structured observability trace to Langfuse if configured (no-op otherwise)."""
    client = _get_langfuse_client()
    if client is None:
        return

    try:
        trace = client.trace(
            name="sentinelsql-query",
            input={"question": question},
            output={
                "executed_sql": executed_sql,
                "is_safe": is_safe,
                "row_count": row_count,
                "status": status,
            },
            metadata={
                "model_name": model_name,
                "latency_ms": latency_ms,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
            },
        )
        trace.update(status_message=status)
        client.flush()
    except Exception as exc:
        logger.debug("Failed to emit Langfuse trace: %s", exc)
