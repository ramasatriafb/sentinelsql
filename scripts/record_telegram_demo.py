"""Automated Playwright chat-style demo video recorder powered by the REAL live API.

Opens the local Telegram-style chat simulator (`scripts/telegram_demo_ui.html`),
queries the live FastAPI backend (`http://127.0.0.1:8000/api/v1/query`), and records
a clean 1280x720 WebM demo with zero personal Telegram chat exposure.

Run (while uvicorn is running on 127.0.0.1:8000):
    python scripts/record_telegram_demo.py
"""

from __future__ import annotations

import time
from pathlib import Path

import httpx
from playwright.sync_api import sync_playwright  # type: ignore[import-not-found]


BASE_URL = "http://127.0.0.1:8000"
HTML_PATH = Path(__file__).parent / "telegram_demo_ui.html"
VIDEO_DIR = Path("docs/demo_videos")


def _type_and_send(page, text: str) -> None:
    inp = page.locator("#input")
    inp.click()
    inp.type(text, delay=28)
    time.sleep(0.4)
    page.locator("#send").click()
    page.evaluate("t => window.addUserMessage(t)", text)
    inp.fill("")


def _call_live_api(question: str) -> dict:
    resp = httpx.post(
        f"{BASE_URL}/api/v1/query",
        json={"question": question},
        timeout=30.0,
    )
    resp.raise_for_status()
    return resp.json()


def record_chat_demo() -> Path:
    VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    file_url = HTML_PATH.resolve().as_uri()

    scenarios = [
        ("Which vendors have the highest total downtime minutes and SLA breach count?", 2.6),
        ("Kota mana yang punya rata-rata latency tertinggi?", 2.4),
        ("Delete all logs from Surabaya", 2.8),
    ]

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1280, "height": 720},
            record_video_dir=str(VIDEO_DIR),
            record_video_size={"width": 1280, "height": 720},
        )
        page = context.new_page()
        page.goto(file_url, wait_until="load")
        time.sleep(1.2)

        # Greeting
        page.evaluate(
            """() => window.addBotMessage({
                answer: "Hi! I'm TelcoPulse by SentinelSQL (read-only). Ask about ODP availability, latency, SLA breaches, or incident tickets.",
                sql: "",
                meta: "Supabase PostgreSQL · read_only_user · 1,164 rows",
                blocked: false
            })"""
        )
        time.sleep(1.6)

        for question, pause_after in scenarios:
            _type_and_send(page, question)
            page.evaluate("() => window.setTyping(true)")
            data = _call_live_api(question)
            tel = data["telemetry"]
            meta = (
                f"Rows: {data['row_count']} | Latency: {tel['latency_ms']:.0f}ms | "
                f"Tokens: {tel['total_tokens']} | Model: {tel['model_name']}"
            )
            page.evaluate(
                "payload => window.addBotMessage(payload)",
                {
                    "answer": data["answer"].replace("**", ""),
                    "sql": data.get("executed_sql") or "",
                    "meta": meta,
                    "blocked": not data.get("is_safe", True),
                },
            )
            time.sleep(pause_after)

        video_path = Path(page.video.path())
        context.close()
        browser.close()

    target = VIDEO_DIR / "telcopulse-chat-demo.webm"
    if target.exists():
        target.unlink()
    video_path.rename(target)
    return target


if __name__ == "__main__":
    out = record_chat_demo()
    print(f"Chat demo video saved to: {out.resolve()}")
