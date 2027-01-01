# Tahap 3 — Production Hardening & Quality Assurance (`SentinelSQL` + `TelcoPulse AI`)

**Tanggal:** 2027-01-01  
**Status:** **SELESAI & TERVERIFIKASI (`22 passed in 0.19s`) ✅**

---

## Ringkasan 5 Fitur yang Dibangun

| # | Fitur | File Utama | Hasil Verifikasi |
| :--- | :--- | :--- | :--- |
| 11 | **Rate Limiting (`slowapi`)** | [`apps/telcopulse/main.py`](../apps/telcopulse/main.py), [`requirements.txt`](../requirements.txt) | `POST /api/v1/query` dibatasi `10/minute` per IP; `/telegram/webhook` dibatasi `30/minute` per IP + handler `RateLimitExceeded` |
| 12 | **GitHub Actions CI/CD** | [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) | Otomatis menjalankan `pytest -v`, import check FastAPI, dan `docker build` setiap push / PR ke `main` |
| 13 | **Upgrade Guardrail ke AST (`sqlglot`)** | [`core/guardrails.py`](../core/guardrails.py), [`tests/test_guardrails.py`](../tests/test_guardrails.py) | Parser AST PostgreSQL penuh (`sqlglot 29.0.1`): memblokir **data-modifying CTE** (`WITH evil AS (DELETE ...)`) dan mengizinkan `--` di dalam string literal → **`22/22 pytest passed`** |
| 14 | **Automated Eval Suite (`evals/`)** | [`evals/eval_dataset.json`](../evals/eval_dataset.json), [`evals/run_evals.py`](../evals/run_evals.py) | 10 skenario uji (6 query analitik termasuk multi-table JOIN & Bahasa Indonesia + 4 serangan keamanan/prompt injection) dengan output tabel Markdown |
| 15 | **Langfuse Observability Hook** | [`core/observability.py`](../core/observability.py) | *Graceful no-op* jika `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY` belum diisi; otomatis mencatat trace (`question`, `executed_sql`, `latency_ms`, `tokens`, `status`) saat aktif |

---

## Peningkatan Keamanan AST (`sqlglot`) vs `sqlparse` + Regex
1. **Menutup celah CTE berbahaya:**  
   Query seperti `WITH evil AS (DELETE FROM site_downtime_logs RETURNING *) SELECT * FROM evil` dimulai dengan `WITH` sehingga bisa lolos filter berbasis prefix. Dengan `statement.walk()` di `sqlglot`, node `exp.Delete` di dalam CTE langsung **terdeteksi & diblokir**.
2. **Menghilangkan *false positive* string literal:**  
   Query valid seperti `WHERE resolution_notes = 'link ok -- verified'` dulu terblokir oleh regex `--`. Dengan tokenizer `sqlglot`, `--` di dalam tanda kutip tetap **diizinkan**.
3. **Injeksi/pembatasan `LIMIT` di level AST:**  
   Menggunakan `statement.limit(max_rows)` dan `exp.Limit(...)` sehingga tidak pernah merusak teks di dalam string literal.

---

## Cara Menjalankan Evaluasi Otomatis (`evals/`)
```powershell
cd C:\Users\ramas\projectmaster\sentinelsql
.venv\Scripts\python.exe evals\run_evals.py
```

## Langkah Selanjutnya (Tahap 4 — Diferensiator SG/AU)
- Ekstrak `core/guardrails.py` + `core/db.py` menjadi **`sentinelsql-mcp`** (open-source Safe PostgreSQL MCP Server).
- Tambahkan **Hybrid RAG (`pgvector` + `tsvector` RRF)** untuk SOP troubleshooting jaringan di `apps/telcopulse/`.
- Tambahkan fitur **Voice Note Telegram** & tulis 1 artikel teknis (Medium/Dev.to/LinkedIn).
