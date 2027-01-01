# Tahap 3.5 — Engineering Depth & Fundamentals (`SentinelSQL v0.4.0`)

**Tanggal:** 2027-01-01  
**Status:** **SELESAI & TERVERIFIKASI (`27 passed in 2.47s`) ✅**

---

## Masalah yang Ditutup (Review Fundamental, General, Kompleksitas)

| Kategori | Celah Sebelumnya | Solusi yang Dibangun | File |
| :--- | :--- | :--- | :--- |
| **Fundamental** | Panggilan Gemini sync memblokir event loop FastAPI | Dibungkus `asyncio.to_thread(...)` agar server tetap responsif bagi user lain | [`core/engine.py`](../core/engine.py) |
| **Fundamental** | Error SQL dari LLM langsung menghasilkan `500` | **1x SQL Self-Correction Retry Loop** (kirim error DB + schema balik ke LLM → validasi ulang `sqlglot` AST → eksekusi) | [`core/engine.py`](../core/engine.py) |
| **Fundamental** | Log teks polos tanpa korelasi request | **Structured JSON Logging** + middleware **`X-Request-ID`** | [`core/logging_utils.py`](../core/logging_utils.py), [`apps/telcopulse/main.py`](../apps/telcopulse/main.py) |
| **Fundamental** | Belum ada tes API/webhook/retry | Tambah `tests/test_api.py` (5 tes baru: `/health`, `X-Request-ID`, webhook `403`, `/api/v1/query`, retry self-correction, introspector PK/FK) → **`27/27 pytest passed`** | [`tests/test_api.py`](../tests/test_api.py) |
| **General** | Schema masih di-hardcode per domain | **`core/introspector.py`** otomatis membaca tabel, kolom, PK, & FK dari PostgreSQL mana pun (di-cache di memori; tetap tertutup untuk LLM) | [`core/introspector.py`](../core/introspector.py) |
| **General** | `core/` belum bisa di-install sebagai package | Tambah **`pyproject.toml`** (`sentinelsql v0.4.0`) siap untuk ekstraksi `sentinelsql-mcp` | [`pyproject.toml`](../pyproject.toml) |
| **Kompleksitas** | `evals/` belum membandingkan angka ground truth | Tambah dukungan **`golden_sql`** di `eval_dataset.json` & `run_evals.py` untuk verifikasi akurasi nilai baris | [`evals/run_evals.py`](../evals/run_evals.py) |
| **Keamanan** | Data DB di tahap sintesis berpotensi *indirect prompt injection* | Prompt sintesis kini secara eksplisit menandai baris JSON sebagai **untrusted data** | [`core/engine.py`](../core/engine.py) |

---

## Ringkasan Verifikasi
- **`pytest -v`:** **`27 passed, 1 warning in 2.47s`**
  - `22` tes AST guardrail (`core/guardrails.py`)
  - `5` tes API, `X-Request-ID`, webhook secret `403`, self-correction retry loop, & schema introspector PK/FK
- **Diagram Arsitektur v0.4.0:** [`docs/architecture-v04.jpg`](architecture-v04.jpg)

## Langkah Selanjutnya (**Tahap 4 — Diferensiator SG/AU**)
- Ekstrak `core/` menjadi **`sentinelsql-mcp`** (open-source Safe PostgreSQL MCP Server).
- Tambahkan **Hybrid RAG (`pgvector` + `tsvector` RRF)** untuk SOP troubleshooting jaringan.
- Tambahkan *multi-turn conversation memory*, *query result caching* (Redis/TTL), & *schema pruning* untuk DB 100+ tabel.
