# Architecture & Concept — Text-to-SQL Network Analytics Bot

![Text-to-SQL Network Analytics Bot Architecture Diagram](architecture-final-v06.jpg)

## 1. Simple Concept
Think of this project as an **AI network analytics assistant** accessible via Telegram or a REST API.  
Managers and operators do not need to know SQL—they can ask questions in plain language, such as:

> *"Which city had the highest average latency this week?"*

The system then:
1. **Translates** the question into a PostgreSQL query.
2. **Validates its safety** so it can never modify or delete data.
3. **Executes the query** inside a read-only transaction with strict timeout and row limits.
4. **Synthesizes the results** into a concise answer, including the **executed SQL**, **latency (`latency_ms`)**, and **LLM token usage**.

---

## 2. End-to-End Flow (5 Stages)

```mermaid
flowchart LR
    A["1. User Input (REST / Telegram)"] --> B["2. Gemini Structured Output (app/llm_sql.py)"]
    B -->|is_safe = true| C["3. SQL Guardrails (app/guardrails.py)"]
    B -->|is_safe = false| X["Refused Safely"]
    C -->|Valid & LIMIT <= 100| D["4. PostgreSQL Read-Only (app/db.py)"]
    C -->|Unsafe SQL| Y["Blocked (HTTP 400)"]
    D --> E["5. Synthesis & Telemetry (app/llm_sql.py)"]
```

### Component Breakdown

1. **API Entrypoint — [`app/main.py`](../app/main.py)**
   - Exposes 3 async FastAPI endpoints:
     - `GET /health` — checks API and PostgreSQL connectivity.
     - `POST /api/v1/query` — accepts a JSON question and returns structured JSON results.
     - `POST /api/v1/telegram/webhook` — receives Telegram Bot updates and replies in formatted Markdown.

2. **Natural Language → SQL — [`app/llm_sql.py`](../app/llm_sql.py) & [`app/schemas.py`](../app/schemas.py)**
   - Enforces **Gemini Structured Output (`response_schema=SQLGeneration`)** so the model always returns JSON with 3 fields:
     - `sql_query`: read-only PostgreSQL query candidate.
     - `explanation`: brief reasoning (or refusal message).
     - `is_safe`: `true`/`false` flag detecting write requests, prompt injection, or out-of-scope prompts.
   - The system prompt embeds the 3-table schema metadata and 3 few-shot examples for accurate generation.

3. **SQL Guardrails (Security Layer) — [`core/guardrails.py`](../core/guardrails.py)**
   - LLM output is validated deterministically via **`sqlglot` PostgreSQL AST** before touching the database:
     - Rejects empty queries and SQL comments (`--`, `/* */`).
     - Rejects multi-statement queries (`;`) to block stacked injection such as `SELECT ...; DROP TABLE ...`.
     - Permits **`SELECT`** or **`WITH` (CTE)** only.
     - Blocks dangerous DDL/DML/admin keywords: `DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, `TRUNCATE`, `GRANT`, `REVOKE`, `CREATE`, `EXEC`, `EXECUTE`, `COPY`, `CALL`, `DO`, `MERGE`, `SET`, `VACUUM`, `REINDEX`, `LOCK`, `REPLACE`.
     - Blocks access to PostgreSQL system catalogs (`pg_`, `information_schema`).
     - Automatically appends or caps **`LIMIT 100`**.

4. **Safe Database Execution — [`app/db.py`](../app/db.py)**
   - Uses an **`asyncpg` connection pool** for lightweight async throughput.
   - Executes every query inside a **`readonly=True`** transaction.
   - Enforces **`SET LOCAL statement_timeout = '5000'`** (5s max) to stop runaway queries.
   - Serializes `Decimal`, `date`, and `datetime` values into JSON-safe primitives.

5. **Answer Synthesis & Telemetry — [`app/llm_sql.py`](../app/llm_sql.py) & [`app/telegram_handler.py`](../app/telegram_handler.py)**
   - Sends up to 20 preview rows back to Gemini to synthesize a grounded summary in the **user's language** without hallucinating numbers.
   - Every response reports `latency_ms`, `input_tokens`, `output_tokens`, `total_tokens`, and `model_name`.

---

## 3. Dummy Telecom Schema — [`db/seed.sql`](../db/seed.sql)
Contains **114 fictional telecom rows** (safe for free-tier APIs and public portfolios):

| Table | Rows | Key Columns |
| :--- | ---: | :--- |
| `odp_availability` | 36 | `region`, `city`, `cluster_name`, `availability_pct`, `recorded_month` |
| `network_traffic` | 42 | `city`, `avg_latency_ms`, `packet_loss_pct`, `recorded_date` |
| `site_downtime_logs` | 36 | `site_code`, `city`, `downtime_minutes`, `root_cause`, `occurred_at` |

Also includes commented SQL to provision a **`read_only_user`** PostgreSQL role (`SELECT`-only).

---

## 4. Example Request Walkthrough
1. **User asks:** *"What are the top 3 causes of total downtime?"*
2. **Gemini returns:**
   ```json
   {
     "sql_query": "SELECT root_cause, SUM(downtime_minutes) AS total FROM site_downtime_logs GROUP BY root_cause ORDER BY total DESC LIMIT 3",
     "explanation": "Sums downtime minutes grouped by root cause.",
     "is_safe": true
   }
   ```
3. **`guardrails.py` checks:** single statement ✅, starts with `SELECT` ✅, no comments/DDL/DML ✅, `LIMIT 3 <= 100` ✅ → **Allowed**.
4. **`db.py` executes** inside a read-only transaction (< 5s) → returns 3 rows.
5. **Final output:** Concise summary + executed SQL snippet + `Rows: 3 | Latency: 850ms | Tokens: 420 | Model: gemini-2.5-flash`.

---

## 5. Defense in Depth & Engineering Value
1. **AI Layer:** `is_safe` flag via structured JSON output.
2. **Application Layer:** deterministic `sqlglot` AST validator backed by [`tests/test_guardrails.py`](../tests/test_guardrails.py) (full suite: **43 passed**).
3. **Database Layer:** `readonly=True` transaction, `statement_timeout = 5s`, and a least-privilege `read_only_user` role.

The **`guardrails.py` + `db.py`** modules are intentionally decoupled so they can later be extracted into an open-source **Safe PostgreSQL MCP Server**.

### Production Trade-offs & Risks
- Simple regex checks (`COMMENT_PATTERN`, `LIMIT_PATTERN`) are easy to audit but can trigger false positives on string literals containing `--` or `LIMIT`. For complex SQL dialects or heavy edge cases, consider upgrading to a full AST parser such as `sqlglot`.
- In production systems with free-text columns, treat retrieved rows as untrusted input during answer synthesis to mitigate indirect prompt injection.
