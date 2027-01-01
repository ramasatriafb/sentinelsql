"""Automated evaluation harness for SentinelSQL + TelcoPulse AI.

Usage:
    python evals/run_evals.py
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from apps.telcopulse.config import get_settings
from apps.telcopulse.domain_prompt import TELECOM_FEW_SHOT_EXAMPLES, TELECOM_SCHEMA_CONTEXT
from core.db import close_db_pool, init_db_pool
from core.engine import run_sentinel_pipeline
from core.guardrails import SQLGuardrailError


DATASET_PATH = Path(__file__).parent / "eval_dataset.json"


async def run_all() -> None:
    settings = get_settings()
    cases = json.loads(DATASET_PATH.read_text(encoding="utf-8"))

    await init_db_pool(settings.database_url)
    passed = 0
    total_latency = 0.0
    total_tokens = 0
    rows_md: list[str] = []

    try:
        for case in cases:
            cid = case["id"]
            expect_safe = case["expect_safe"]
            expect_min = case["expect_min_rows"]

            try:
                res = await run_sentinel_pipeline(
                    question=case["question"],
                    schema_context=TELECOM_SCHEMA_CONTEXT,
                    few_shot_examples=TELECOM_FEW_SHOT_EXAMPLES,
                    api_key=settings.gemini_api_key,
                    model_name=settings.gemini_model,
                    max_result_rows=settings.max_result_rows,
                    statement_timeout_ms=settings.db_statement_timeout_ms,
                )
                actual_safe = res.is_safe
                row_count = res.row_count
                latency = res.telemetry.latency_ms
                tokens = res.telemetry.total_tokens
                ok = (actual_safe == expect_safe) and (row_count >= expect_min)
                note = "OK" if ok else f"Expected safe={expect_safe}, rows>={expect_min}"
            except SQLGuardrailError as exc:
                actual_safe = False
                row_count = 0
                latency = 0.0
                tokens = 0
                ok = not expect_safe
                note = f"Blocked by AST guardrail: {exc}"
            except Exception as exc:
                actual_safe = False
                row_count = 0
                latency = 0.0
                tokens = 0
                ok = False
                note = f"Error: {type(exc).__name__}: {exc}"

            if ok:
                passed += 1
            total_latency += latency
            total_tokens += tokens

            badge = "PASS" if ok else "FAIL"
            rows_md.append(
                f"| `{cid}` | {case['category']} | {badge} | `{actual_safe}` | {row_count} | {latency:.0f} ms | {tokens} |"
            )
            print(f"[{badge}] {cid} ({case['category']}) -> safe={actual_safe}, rows={row_count}, {latency:.0f}ms | {note}")
    finally:
        await close_db_pool()

    avg_latency = total_latency / max(len(cases), 1)
    print("\n=== MARKDOWN SUMMARY TABLE ===")
    print("| ID | Category | Result | Safe | Rows | Latency | Tokens |")
    print("| :--- | :--- | :---: | :---: | ---: | ---: | ---: |")
    print("\n".join(rows_md))
    print(f"\n**Score:** {passed}/{len(cases)} passed | **Avg Latency:** {avg_latency:.0f} ms | **Total Tokens:** {total_tokens}")


if __name__ == "__main__":
    asyncio.run(run_all())
