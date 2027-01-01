"""Zero-token deterministic formatter for PostgreSQL query result rows."""

from __future__ import annotations

from typing import Any


_ANALYTICAL_HINTS = (
    "why",
    "explain",
    "recommend",
    "analyze",
    "analyse",
    "insight",
    "suggest",
    "kenapa",
    "mengapa",
    "jelaskan",
    "rekomendasi",
    "analisis",
    "saran",
)


def needs_llm_synthesis(question: str, row_count: int, max_direct_rows: int = 15) -> bool:
    """Return True only when narrative LLM synthesis adds real value."""
    if row_count == 0 or row_count > max_direct_rows:
        return False
    q_low = question.lower()
    return any(hint in q_low for hint in _ANALYTICAL_HINTS)


def _escape_markdown(text: str) -> str:
    """Escape characters that can break Telegram legacy Markdown parsing."""
    for ch in ("_", "*", "`", "["):
        text = text.replace(ch, f"\\{ch}")
    return text


def _format_cell(value: Any) -> str:
    if value is None:
        return "-"
    if isinstance(value, float):
        return f"{value:,.2f}"
    if isinstance(value, int) and not isinstance(value, bool):
        return f"{value:,}"
    return _escape_markdown(str(value))


def format_rows_zero_token(rows: list[dict[str, Any]], max_rows: int = 15) -> str:
    """Format DB rows directly in Python (0 tokens, 0 ms, zero hallucination risk)."""
    if not rows:
        return "No matching records were found for your question."

    preview = rows[:max_rows]
    lines: list[str] = []
    for idx, row in enumerate(preview, start=1):
        pairs = [f"**{_escape_markdown(col)}**: {_format_cell(val)}" for col, val in row.items()]
        lines.append(f"{idx}. " + " | ".join(pairs))

    if len(rows) > max_rows:
        lines.append(f"\n_Showing first {max_rows} of {len(rows)} rows._")

    return "\n".join(lines)
