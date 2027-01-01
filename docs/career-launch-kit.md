# Career Launch Kit — `SentinelSQL` + `TelcoPulse AI`

Ready-to-use assets for **SG/AU remote Applied AI & Data Engineer** applications.

---

## 1. Loom / LinkedIn Demo Script (60 Seconds, English)

- **[0:00–0:08] Hook:**  
  *"Most Text-to-SQL demos just send a prompt to an LLM, run the SQL, and hope it doesn't drop production. I built **SentinelSQL** to solve that."*
- **[0:08–0:22] Architecture (`docs/architecture-final-v06.jpg`):**  
  *"It separates a reusable security-first core from the telecom case study, **TelcoPulse AI**. Every query goes through `sqlglot` PostgreSQL AST validation, a read-only `asyncpg` transaction with a 5-second timeout, and a least-privilege `read_only_user` role."*
- **[0:22–0:40] Live Demo (`/vendors` + Attack Block):**  
  *"Here on Telegram, `/vendors` returns real downtime and SLA breach numbers from a 1,164-row Supabase warehouse with zero LLM tokens. And if someone tries `Delete all logs from Surabaya` or probes `pg_roles`, it's safely blocked before touching the database."*
- **[0:40–0:53] Engineering Depth & Ecosystem:**  
  *"Under the hood: non-blocking async calls, a 1x SQL self-correction loop, exponential backoff on `429`/`503`, a SHA-256 TTL cache, **`sentinelsql-mcp`** for Claude/Cursor/Antigravity, and a `pgvector` + `tsvector` RRF Hybrid RAG module."*
- **[0:53–1:00] Closing:**  
  *"43/43 automated tests passing, 2/2 ground-truth SQL matches, and GitHub Actions CI green. Links are in the description — feedback welcome!"*

---

## 2. CV / Resume Bullet Points (ATS-Friendly, Quantified)

**SentinelSQL & TelcoPulse AI — Open-Source Read-Only Text-to-SQL Engine** | *Python, FastAPI, PostgreSQL, Gemini API, Docker, MCP*
- Built a reusable read-only Text-to-SQL engine (**SentinelSQL**) backed by `sqlglot` PostgreSQL AST validation (blocking DDL/DML, comments, system catalogs, and data-modifying CTEs), `readonly=True` `asyncpg` transactions, `statement_timeout = 5s`, and a least-privilege `read_only_user` role.
- Deployed **TelcoPulse AI**, a telecom network analytics API and Telegram Bot over a normalized 6-table + 1-view PostgreSQL warehouse (**1,164 rows**), adding `slowapi` rate limiting, `X-Request-ID` JSON logs, non-blocking `asyncio.to_thread` execution, 1x SQL self-correction retries, and `429`/`503` exponential backoff.
- Reduced LLM token usage by **45–100%** on repeated and tabular queries using a deterministic Python row formatter, a 5-minute SHA-256 TTL cache, and 4 zero-token Telegram shortcut commands (`/vendors`, `/sla`, `/tickets`, `/odp`).
- Packaged **`sentinelsql-mcp`** (3 read-only MCP tools: `list_schema`, `validate_sql`, `query_readonly`) and a `pgvector` + `tsvector` Reciprocal Rank Fusion (`k=60`) Hybrid RAG module; verified with **43/43 pytest checks**, **GitHub Actions CI/CD**, and **9/10 live evals (2/2 ground-truth SQL match, 1,848 ms avg latency)**.

---

## 3. Technical Article Outline (Medium / Dev.to / LinkedIn)

**Title:** *Building SentinelSQL: Production-Safe PostgreSQL Text-to-SQL with `sqlglot` AST, Retry Loops, and MCP*

1. **Why Most Text-to-SQL Demos Fail in Production** (write risk, write-CTEs, event-loop blocking, token bloat, `503` spikes).
2. **Defense in Depth (3 Layers):** AI structured output (`is_safe`) → `sqlglot` AST validator (why regex/`sqlparse` failed on string literals & write-CTEs) → PostgreSQL `read_only_user` + `readonly=True` + `5s` timeout.
3. **Reliability & FinOps Lessons from Live Evals:** How a real `503 UNAVAILABLE` spike led to exponential backoff (`1.0s`/`2.0s`), lazy `asyncpg` pool reconnect, SHA-256 TTL caching, and `0-token` tabular formatting.
4. **Decoupling Core vs Domain:** Reusing the exact same `core/` in FastAPI, Telegram Bot, and **`sentinelsql-mcp`** (`list_schema`, `validate_sql`, `query_readonly`).
5. **What's Next:** Wiring `pgvector` + `tsvector` RRF Hybrid RAG for SOP runbooks and building a LangGraph triage agent.

---

## 4. Cold DM Template (Hiring Manager / CTO SG/AU)

> Hi [Name], I noticed [Company] is building [AI/data product]. I'm a Data & Applied AI Engineer (7+ yrs telecom data ops) and recently shipped **SentinelSQL**, an open-source read-only PostgreSQL Text-to-SQL engine with `sqlglot` AST guardrails, an MCP server (`sentinelsql-mcp`), and 43/43 automated tests.
>
> Here's the repo & 60s architecture overview: https://github.com/ramasatriafb/sentinelsql
>
> Would love to share how I'd approach safe AI data access for your team if you're hiring remote engineers. Best, Rama.
