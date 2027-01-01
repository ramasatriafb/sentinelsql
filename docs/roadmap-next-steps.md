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

## Tahap 3 — Production Hardening & Quality Assurance *(Nilai Jual Senior)*
- [ ] **11. Tambahkan `slowapi` (rate limiting)** + opsional caching query ringan agar kuota Gemini & DB aman.
- [ ] **12. Pasang GitHub Actions CI/CD** (`.github/workflows/ci.yml`): otomatis jalankan `pytest -v` dan cek `docker build` setiap push.
- [ ] **13. Upgrade guardrail ke AST parser penuh (`sqlglot`)** dan tambahkan tes untuk *edge cases* lanjutan (subquery, *indirect prompt injection* dari data DB).
- [ ] **14. Tambahkan evaluasi otomatis (`evals/`):** 20–30 skenario pertanyaan telko (`eval_dataset.json` + `run_evals.py`) untuk mengukur akurasi SQL & latency (misal Flash vs Pro).
- [ ] **15. Integrasikan Langfuse tracing** untuk memantau biaya token & jejak setiap panggilan LLM.

---

## Tahap 4 — Ekspansi Roadmap *(Diferensiator SG/AU)*
- [ ] **16. Bangun `sentinelsql-mcp`:** ekstrak `core/guardrails.py` + `core/db.py` menjadi **Safe PostgreSQL MCP Server** open-source (bisa dipakai di Claude Desktop, Cursor, atau Antigravity).
- [ ] **17. Tambahkan Hybrid RAG (`pgvector` + `tsvector` RRF)** di `apps/telcopulse/` untuk mencari SOP troubleshooting jaringan.
- [ ] **18. Tambahkan fitur Voice Note Telegram** (kirim suara → transkrip → jalankan analisis otomatis).
- [ ] **19. Tulis 1 artikel teknis** (Medium/Dev.to/LinkedIn): *"Building SentinelSQL: Production-Safe Text-to-SQL with Read-Only Roles, Guardrails & Telemetry."*
