"""Telegram webhook formatting and reply sender for TelcoPulse AI."""

from __future__ import annotations

import logging

import httpx

from core.schemas import QueryResponse


logger = logging.getLogger(__name__)


def format_telegram_reply(result: QueryResponse) -> str:
    """Format a QueryResponse into a readable Telegram Markdown message."""
    t = result.telemetry
    lines = [
        "*TelcoPulse AI — Network Analytics*",
        "",
        result.answer,
    ]

    if result.executed_sql:
        lines.extend(
            [
                "",
                "*Executed SQL (SentinelSQL read-only):*",
                "```sql",
                result.executed_sql,
                "```",
            ]
        )

    lines.extend(
        [
            "",
            f"_Rows: {result.row_count} | Latency: {t.latency_ms:.0f}ms | Tokens: {t.total_tokens} | Model: {t.model_name}_",
        ]
    )
    return "\n".join(lines)


async def send_telegram_message(bot_token: str, chat_id: int, text: str) -> None:
    """Send a Markdown message to Telegram, falling back to plain text on parse errors."""
    if not bot_token:
        return

    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "Markdown",
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(url, json=payload)
        if resp.status_code != 200:
            logger.warning(
                "Telegram Markdown send failed (HTTP %s); retrying as plain text.",
                resp.status_code,
            )
            plain_payload = {
                "chat_id": chat_id,
                "text": text.replace("*", "").replace("`", ""),
            }
            fallback = await client.post(url, json=plain_payload)
            if fallback.status_code != 200:
                logger.error(
                    "Telegram plain-text fallback also failed (HTTP %s).",
                    fallback.status_code,
                )
