# Roadmap & Daftar Langkah Selanjutnya — SentinelSQL & TelcoPulse AI

Daftar ini diurutkan dari prioritas terdekat (jalan lokal & deploy) hingga ekspansi tingkat **Senior / Staff Applied AI Engineer (SG/AU)**.

---

## Tahap 1 — Jalan Lokal & Rapikan Repo *(Prioritas Utama)* — [Log Detail](stage-1-local-setup.md)
- [x] **1. Buat `.venv` lokal di `C:\Users\ramas\projectmaster\sentinelsql`** dan hapus folder lama `C:\Users\ramas\text-to-sql-network-bot` (`pytest`: **`19 passed in 0.12s`**).
- [x] **2. Setup file `.env`** dari [`.env.example`](../.env.example) — **`GEMINI_API_KEY` (`gemini-3.5-flash-lite`) terverifikasi**.
- [x] **3. Buat database PostgreSQL gratis** di **Supabase** → [`seed.sql`](../apps/telcopulse/db/seed.sql) terisi (**36 / 42 / 36 baris**) + role **`read_only_user`** aktif (**`DELETE` diblokir**).
- [x] **4. Tes end-to-end lokal:** **LULUS** (`is_safe: True`, `row_count: 3`, jawaban akurat, `964 tokens`).
- [x] **5. Tes build Docker** (`docker build -t sentinelsql-telcopulse .`) — **selesai (`exit code 0`, `sentinelsql-telcopulse:latest`)**.
- [x] **6. Inisialisasi Git & push ke GitHub** — **selesai** (`f7e85ee` → `https://github.com/ramasatriafb/sentinelsql`, branch `main`).

---

## Tahap 2 — Live Demo & Portofolio *(Supaya Recruiter Langsung Percaya)* — [Log Detail](stage-2-deploy-demo.md)
- [x] **7. Hubungkan Telegram Bot** — **LIVE** (`@telcopulse_sentinel_bot`, webhook aktif & dilindungi `TELEGRAM_WEBHOOK_SECRET`).
- [x] **8. Deploy live demo (gratis tanpa CC)** — menggunakan **Cloudflare Quick Tunnel (`cloudflared`)** (`Render` minta CC, `HF Docker` paid).
- [ ] **9. Rekam video demo Loom 60 detik:** tampilkan pertanyaan bahasa Inggris di Telegram → keluar jawaban + SQL aman + telemetri token/latency.
- [x] **10. Perbarui diagram arsitektur** — selesai di [`docs/architecture-live.jpg`](architecture-live.jpg) (stack live terbaru: `gemini-3.5-flash-lite`, Supabase `read_only_user`, `@telcopulse_sentinel_bot`, tanpa typo).

---

## Tahap 3 — Production Hardening & Quality Assurance *(Nilai Jual Senior)* — [Log Detail](stage-3-hardening.md)
- [x] **11. Tambahkan `slowapi` (rate limiting)** (`10/min` query, `30/min` Telegram webhook) di `apps/telcopulse/main.py`.
- [x] **12. Pasang GitHub Actions CI/CD** (`.github/workflows/ci.yml`): otomatis jalankan `pytest -v`, import check, dan `docker build` setiap push.
- [x] **13. Upgrade guardrail ke AST parser penuh (`sqlglot`)** — memblokir data-modifying CTE & bebas *false positive* string literal (**`22/22 pytest passed`**).
- [x] **14. Tambahkan evaluasi otomatis (`evals/`):** `eval_dataset.json` (10 skenario analitik & keamanan) + `run_evals.py` dengan output tabel Markdown.
- [x] **15. Integrasikan Langfuse tracing hook** (`core/observability.py`, *graceful no-op* saat key belum diisi).

---

## Tahap 3.5 — Engineering Depth & Fundamentals (`v0.4.0`) — [Log Detail](stage-3.5-fundamentals.md)
- [x] **15a. Non-blocking async (`asyncio.to_thread`) + 1x SQL Self-Correction Retry Loop** di `core/engine.py`.
- [x] **15b. Auto Schema Introspector (`core/introspector.py`)** + **Structured JSON Logging (`X-Request-ID`)**.
- [x] **15c. Packaging `pyproject.toml`** + **API/Retry/Introspector tests** (`27/27 pytest passed`).
- [x] **15d. Ground-truth `golden_sql` support** di `evals/run_evals.py` & prompt guard *untrusted data*.

## Tahap 4 — Ekspansi Roadmap *(Diferensiator SG/AU)*
- [x] **16. Bangun `sentinelsql-mcp`:** ekstrak `core/guardrails.py` + `core/db.py` + `core/introspector.py` menjadi **Safe PostgreSQL MCP Server** ([`docs/stage-5-sentinelsql-mcp.md`](stage-5-sentinelsql-mcp.md), `39/39 pytest passed`).
- [x] **17. Tambahkan Hybrid RAG (`pgvector` + `tsvector` RRF)** — skema HNSW + GIN + 5 SOP runbook + `core/rag.py` ([`docs/stage-6-hybrid-rag.md`](stage-6-hybrid-rag.md), `43/43 pytest passed`).
- [ ] **18. Tambahkan fitur Voice Note Telegram** (kirim suara → transkrip → jalankan analisis otomatis).
- [ ] **19. Tulis 1 artikel teknis** (Medium/Dev.to/LinkedIn): *"Building SentinelSQL: Production-Safe Text-to-SQL with Read-Only Roles, Guardrails & Telemetry."*
