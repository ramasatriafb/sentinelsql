# Tahap 6 — Hybrid RAG (`pgvector` + `tsvector` RRF) (`stage/06-hybrid-rag-pgvector`)

**Tanggal:** 2027-01-01  
**Branch:** `stage/06-hybrid-rag-pgvector` → merged ke `main`  
**Status:** **SELESAI & TERVERIFIKASI (`43 passed`) ✅**

---

## Kenapa Hybrid RAG (`pgvector` + `tsvector` RRF)?
Sebelumnya, `TelcoPulse AI` hanya menjawab pertanyaan **data terstruktur (SQL)** (*"Berapa downtime Ericsson?"*).  
Dengan **Hybrid RAG** di dalam **1 database PostgreSQL Supabase yang sama** ($0 biaya tambahan, tanpa Vector DB terpisah!), sistem siap menjawab pertanyaan **SOP troubleshooting tidak terstruktur**:
- **Vector search (`pgvector`, HNSW cosine `<=>`):** menangkap makna semantik pertanyaan.
- **Full-text search (`tsvector`, GIN):** menangkap kode error eksak seperti **`ERR-OPT-401`**, **`ERR-PWR-204`**, **`ERR-RRU-502`**.
- **Reciprocal Rank Fusion (`k = 60`):** menggabungkan ranking keduanya secara adil tanpa perlu kalibrasi skala skor manual.

---

## File yang Dibuat
- **Skema + 5 SOP Runbook Seed:** [`apps/telcopulse/db/rag_schema.sql`](../apps/telcopulse/db/rag_schema.sql)
  - Extension `vector`, tabel `sop_documents` (768-d `vector`, generated `tsvector`, `content_hash` unik untuk ingestion *idempotent*), index **HNSW** + **GIN**, disable RLS, `GRANT SELECT TO read_only_user`.
- **Modul Core Hybrid RAG:** [`core/rag.py`](../core/rag.py)
  - `chunk_text(...)` & `extract_pdf_chunks(...)` (PyMuPDF opsional, ringan di RAM 12 GB).
  - `build_hybrid_rrf_sql(rrf_k=60)` (parameterized `$1..$4`, aman dari SQL injection).
  - `compute_rrf_scores(...)` (pure-Python RRF scorer untuk unit test & A/B benchmarking).
- **Unit Tests:** [`tests/test_rag.py`](../tests/test_rag.py) (`4` tes baru → total **`43/43 pytest passed`**).

## Cara Mengaktifkan Tabel SOP di Supabase
1. Buka **Supabase Dashboard → SQL Editor → New query**.
2. Copy seluruh isi [`apps/telcopulse/db/rag_schema.sql`](../apps/telcopulse/db/rag_schema.sql) → klik **`Run`**.
3. Sekarang tabel `sop_documents` berisi 5 runbook SOP telekomunikasi (Fiber Cut, Power Outage, RRU Hardware, Latency/PRB, ODP Capacity) dan siap di-query secara *read-only*!
