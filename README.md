# SentinelSQL

**Security-First, Read-Only Text-to-SQL Engine for PostgreSQL** — featuring **TelcoPulse AI** as its flagship telecom network reliability case study.

![SentinelSQL Complete System Design v0.6.0](docs/architecture-final-v06.jpg)

## Two Projects, One Clean Architecture
| Layer | Name | Purpose |
| :--- | :--- | :--- |
| **Core (Global Engine)** | **`core/` — SentinelSQL** | Reusable Text-to-SQL engine: `sqlglot` PostgreSQL AST guardrails, `asyncpg` read-only pool with timeouts, Gemini structured output, TTL cache, schema introspection, and hybrid RAG (`pgvector` + `tsvector` RRF). |
| **Case Study (Subproject)** | **`apps/telcopulse/` — TelcoPulse AI** | Real-world telecom network analytics deployment powered by SentinelSQL (`odp_availability`, `network_traffic`, `site_downtime_logs` + Telegram Bot + FastAPI). |

## Repository Structure

```text
sentinelsql/
├── core/                           # Reusable SentinelSQL engine
│   ├── cache.py                    # In-memory TTL cache (SHA-256 scoped key)
│   ├── db.py                       # asyncpg pool, readonly=True, statement_timeout
│   ├── engine.py                   # Structured SQL, retry loop, backoff, telemetry
│   ├── formatter.py                # Direct row formatter + Telegram Markdown escape
│   ├── guardrails.py               # sqlglot PostgreSQL AST read-only validator
│   ├── introspector.py             # Cached PK/FK PostgreSQL schema reader
│   ├── logging_utils.py            # JSON log formatter + request_id context
│   ├── observability.py            # Optional Langfuse tracing hook (no-op default)
│   ├── rag.py                      # pgvector + tsvector RRF chunking & SQL builder
│   └── schemas.py                  # Pydantic v2 models
├── apps/
│   └── telcopulse/                 # Subproject: Telecom Network Ops case study
│       ├── __init__.py
│       ├── config.py               # .env settings
│       ├── domain_prompt.py        # Telecom schema metadata & few-shot examples
│       ├── main.py                 # FastAPI app (/health, /api/v1/query, /telegram/webhook)
│       ├── telegram_handler.py     # Telegram Markdown formatter & sender
│       └── db/
│           └── seed.sql            # 114 fictional telecom rows + read_only_user SQL
├── tests/
│   └── test_guardrails.py          # 19 security & edge-case pytest tests
├── docs/
│   ├── architecture.jpg
│   ├── architecture-en.md          # English architecture guide
│   └── architecture-id.md          # Panduan arsitektur Bahasa Indonesia
├── .env.example
├── .gitignore
├── Dockerfile                      # Runs apps.telcopulse.main:app on Render free tier
└── requirements.txt
```

## Live Evaluation Results (`v0.4.0` — Post-Backoff Retry)
Tested against the normalized **1,164-row Supabase PostgreSQL warehouse** (`read_only_user`, `gemini-3.5-flash-lite`, `sqlglot` AST guardrails, exponential backoff retry):

![Post-Backoff Live Evaluation Report](docs/testing-results-latest.jpg)

- **Overall Score:** **`9/10 passed`** *(up from `8/10`; `6/6` analytics queries **`100%`**, `2/2` Ground Truth SQL **`MATCH`**, `safe-03` & `safe-04` saved live by `429`/`503` backoff retry; `sec-04` failed closed on burst `503`)*
- **Unit, AST & API Tests:** **`43/43 pytest passed`** | **HTTP Smoke Test:** **`4/4 passed`**
- **Avg Latency:** `1,848 ms` | **Total Tokens (10 cases):** `18,993`
- Full breakdown: [docs/testing-report.md](docs/testing-report.md) · [docs/eval-results.md](docs/eval-results.md)

## Documentation
- **Overview (ID):** [docs/project-overview-id.md](docs/project-overview-id.md) · **MCP Explained (ID):** [docs/mcp-explained-id.md](docs/mcp-explained-id.md)
- **Bahasa Indonesia:** [docs/architecture-id.md](docs/architecture-id.md)
- **Roadmap & Stage Logs:** [Roadmap](docs/roadmap-next-steps.md) · [Stage 1](docs/stage-1-local-setup.md) · [Stage 2](docs/stage-2-deploy-demo.md) · [Stage 3](docs/stage-3-hardening.md) · [Stage 3.5](docs/stage-3.5-fundamentals.md) · [Stage 4 FinOps](docs/stage-4-finops-token-saver.md) · [Stage 4 Review](docs/stage-4-review.md) · [Stage 5 MCP](docs/stage-5-sentinelsql-mcp.md) · [Stage 6 Hybrid RAG](docs/stage-6-hybrid-rag.md) · [Data Model v2](docs/data-model-v2.md) · [Eval Results](docs/eval-results.md)

## Local Setup & Testing

```powershell
# 1. Create virtual environment & install dependencies
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. Configure environment variables
Copy-Item .env.example .env
# Fill in GEMINI_API_KEY (Google AI Studio) and DATABASE_URL (Supabase/Neon)

# 3. Run SentinelSQL security tests
pytest -v

# 4. Run TelcoPulse AI API locally
uvicorn apps.telcopulse.main:app --reload
# Open Swagger UI at http://localhost:8000/docs
```

## Docker Build & Run

```powershell
docker build -t sentinelsql-telcopulse .
docker run --rm -p 8000:8000 --env-file .env sentinelsql-telcopulse
```

## Roadmap
- [x] `core/` — SentinelSQL read-only Text-to-SQL engine & guardrails (`19/19` tests passing)
- [x] `apps/telcopulse/` — Telecom analytics REST API & Telegram Bot
- [x] `apps/telcopulse/` — Hybrid RAG (`pgvector` + `tsvector` RRF) schema & engine for network SOPs (`core/rag.py`, `rag_schema.sql`)
- [x] `sentinelsql-mcp` — Safe PostgreSQL MCP Server (`apps/mcp_server/`, `list_schema`, `validate_sql`, `query_readonly`)
