# Ringkasan Fungsi Ekosistem — `SentinelSQL` + `TelcoPulse AI` (`v0.6.0`)

![SentinelSQL Final Ecosystem Architecture](architecture-final-v06.jpg)

Seluruh repositori **`SentinelSQL` + `TelcoPulse AI`** merupakan **1 ekosistem AI Analytics lengkap** yang terdiri dari **4 pilar utama**:

---

## 1. Core Engine (`core/`) — "Mesin Utama yang Aman & Hemat"
Domain-agnostic dan dapat digunakan ulang untuk **database PostgreSQL industri apa saja**:
- **[`core/guardrails.py`](../core/guardrails.py)** — *Satpam SQL (`sqlglot` AST)*. Hanya mengizinkan `SELECT`/`WITH`, memblokir DDL/DML (`DROP/DELETE/UPDATE/INSERT`), memblokir *write CTE* (`WITH evil AS (DELETE ...)`), memblokir `pg_*`/`information_schema`, dan membatasi **`LIMIT <= 100`**.
- **[`core/db.py`](../core/db.py)** — *Penjaga Database (`asyncpg`)*. Menjalankan query dalam transaksi **`readonly=True`** dengan **`statement_timeout = 5 detik`**.
- **[`core/engine.py`](../core/engine.py)** — *Otak Text-to-SQL*. Menerjemahkan bahasa manusia → JSON SQL lewat Gemini (`gemini-3.5-flash-lite`), **non-blocking (`asyncio.to_thread`)**, **1x SQL self-correction retry**, dan **exponential backoff retry `429`/`503`**.
- **[`core/cache.py`](../core/cache.py)** — *TTL Query Cache*. Menyimpan hasil pertanyaan berulang (TTL **5 menit**, key SHA-256) → **`0 token`, `<10 ms`**.
- **[`core/formatter.py`](../core/formatter.py)** — *Formatter `0-Token`*. Menampilkan hasil tabel langsung via Python (hemat ~50% token & 0 halusinasi angka) + escape Markdown Telegram.
- **[`core/introspector.py`](../core/introspector.py)** — *Pembaca Skema Otomatis*. Mengambil daftar tabel, kolom, PK, & FK dari database mana pun (di-cache).
- **[`core/logging_utils.py`](../core/logging_utils.py) & [`core/observability.py`](../core/observability.py)** — Log JSON terstruktur dengan `X-Request-ID` + hook tracing **Langfuse** opsional.

---

## 2. Studi Kasus Telekomunikasi (`apps/telcopulse/`) — "Aplikasi Nyata"
Penerapan `SentinelSQL` pada **Data Warehouse Telco v2** (6 tabel + 1 view, **1.164 baris**):
- **[`apps/telcopulse/main.py`](../apps/telcopulse/main.py)** — API FastAPI (`/health`, `/api/v1/query`, `/api/v1/telegram/webhook`) dengan **rate limit `slowapi`** (`10/min`, `30/min`), secret token webhook (`403`), dan redaksi log `httpx`.
- **[`apps/telcopulse/shortcuts.py`](../apps/telcopulse/shortcuts.py)** — 4 perintah cepat **`0 token`** di Telegram: `/vendors`, `/sla`, `/tickets`, `/odp`.
- **[`apps/telcopulse/telegram_handler.py`](../apps/telcopulse/telegram_handler.py)** — Pengirim balasan Markdown + **fallback plain-text otomatis**.
- **[`apps/telcopulse/db/seed_v2.sql`](../apps/telcopulse/db/seed_v2.sql)** — Data warehouse ternormalisasi (`sites_inventory`, `odp_availability`, `network_traffic`, `site_downtime_logs`, `incident_tickets`, `sla_monthly_summary`, `vw_site_health_overview`).

---

## 3. Developer Tool Open-Source (`apps/mcp_server/`) — "Colokan USB-C untuk AI"
- **[`apps/mcp_server/server.py`](../apps/mcp_server/server.py)** (`sentinelsql-mcp`) — Membungkus `core/` menjadi **MCP Server** standar agar **Claude Desktop, Cursor, atau Antigravity** dapat mengakses PostgreSQL secara aman melalui 3 *tool*: `list_schema`, `validate_sql`, dan `query_readonly`.

---

## 4. Hybrid RAG (`core/rag.py` + `rag_schema.sql`) — "Buku Panduan SOP"
Jika SQL menjawab **"APA yang terjadi?"**, Hybrid RAG menjawab **"BAGAIMANA cara mengatasinya?"** (`ERR-OPT-401`, `ERR-PWR-204`, `ERR-RRU-502`):
- **Vector Search (`pgvector`, HNSW)** memahami **makna** pertanyaan.
- **Full-Text Search (`tsvector`, GIN)** menangkap **kode error eksak**.
- **Reciprocal Rank Fusion (`k = 60`)** menggabungkan ranking keduanya dalam **1 database PostgreSQL gratis** tanpa Vector DB terpisah.

---

## Ringkasan Kualitas & Keamanan
- **`43/43 pytest passed`** (guardrails AST, API/retry/introspector, FinOps cache/formatter, MCP, & Hybrid RAG).
- **`9/10` live evals** (`6/6` analitik `100%`, `2/2` Ground Truth `MATCH`).
- **GitHub Actions CI/CD** otomatis (`pytest` + import + `docker build`) & **`10` branch** rapi per tahap.
