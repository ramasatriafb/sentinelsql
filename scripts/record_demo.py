"""Automated Playwright demo video recorder for TelcoPulse AI (Swagger UI).

Records a clean 1280x720 WebM demo video against the local FastAPI server
(http://127.0.0.1:8000/docs) without exposing any personal Telegram chats.

Setup (one-time):
    pip install playwright
    playwright install chromium

Run (while uvicorn is running on 127.0.0.1:8000):
    python scripts/record_demo.py
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from playwright.sync_api import sync_playwright  # type: ignore[import-not-found]


BASE_URL = "http://127.0.0.1:8000"
VIDEO_DIR = Path("docs/demo_videos")


def _click_try_it_out(page, op_id_selector: str) -> None:
    block = page.locator(op_id_selector)
    block.scroll_into_view_if_needed()
    time.sleep(0.8)
    block.locator(".opblock-summary").click()
    time.sleep(0.8)
    block.locator("button.try-out__btn").click()
    time.sleep(0.5)


def record_demo() -> Path:
    VIDEO_DIR.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1280, "height": 720},
            record_video_dir=str(VIDEO_DIR),
            record_video_size={"width": 1280, "height": 720},
        )
        page = context.new_page()

        # 1. Open Swagger UI
        page.goto(f"{BASE_URL}/docs", wait_until="networkidle")
        time.sleep(2.0)

        # 2. Execute GET /health
        _click_try_it_out(page, "#operations-Health-health_check_health_get")
        page.locator("#operations-Health-health_check_health_get button.execute").click()
        time.sleep(2.2)

        # Collapse /health
        page.locator("#operations-Health-health_check_health_get .opblock-summary").click()
        time.sleep(0.6)

        # 3. Execute safe analytics query via POST /api/v1/query
        query_block_sel = "#operations-Analytics-query_analytics_api_v1_query_post"
        _click_try_it_out(page, query_block_sel)
        body_box = page.locator(f"{query_block_sel} textarea.body-param__text")
        body_box.fill(
            json.dumps(
                {"question": "Which vendors have the highest total downtime minutes and SLA breach count?"},
                indent=2,
            )
        )
        time.sleep(1.0)
        page.locator(f"{query_block_sel} button.execute").click()
        time.sleep(5.0)
        page.locator(f"{query_block_sel} .live-responses-table").scroll_into_view_if_needed()
        time.sleep(2.5)

        # 4. Execute blocked write attack via POST /api/v1/query
        body_box.fill(json.dumps({"question": "Delete all logs from Surabaya"}, indent=2))
        time.sleep(1.0)
        page.locator(f"{query_block_sel} button.execute").click()
        time.sleep(3.5)
        page.locator(f"{query_block_sel} .live-responses-table").scroll_into_view_if_needed()
        time.sleep(3.0)

        video_path = Path(page.video.path())
        context.close()
        browser.close()

    return video_path


if __name__ == "__main__":
    out = record_demo()
    print(f"Demo video saved to: {out.resolve()}")
