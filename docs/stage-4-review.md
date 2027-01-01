# Analisis & Code Review — `stage/04-finops-token-saver`

**Tanggal:** 2027-01-01  
**Status:** 2 celah kritis langsung diperbaiki & terverifikasi (`34 passed`) ✅

---

## 1. Kelebihan
- **Hemat token signifikan (45–100%):** Formatter Python `0-token`, TTL Cache `5 menit`, dan shortcut Telegram `/vendors`, `/sla`, `/tickets`, `/odp`.
- **0 halusinasi angka:** Hasil numerik diformat langsung dari baris PostgreSQL.
- **Tahan `503`:** Shortcut & cache hit tidak memanggil API LLM sama sekali.
- **Keamanan tetap berlapis:** Semua SQL shortcut tetap melewati `sqlglot` AST validator.
- **Kebersihan log:** `httpx` logger diturunkan ke `WARNING` sehingga `TELEGRAM_BOT_TOKEN` tidak tercetak di log server.

## 2. Kekurangan
- Cache masih *in-memory* (belum shared antar worker/container; produksi: Redis/Upstash).
- Cache key masih *exact normalized string match* (belum semantic cache).
- Format tabel Python lebih teknis dibanding narasi bebas untuk user non-teknis.
- Deteksi `needs_llm_synthesis` masih berbasis keyword sederhana.
- Belum ada invalidasi cache otomatis saat data Supabase berubah.
- Shortcut belum diekspos sebagai endpoint REST (`/api/v1/shortcuts/{name}`).

## 3. Celah Teknis & Status Perbaikan

| Celah | Status | Solusi |
| :--- | :---: | :--- |
| **Tabrakan `cache_key` (`len(schema_context)`)** | ✅ **Diperbaiki** | Diganti ke **SHA-256 hash** dari isi penuh `schema_context` di [`core/engine.py`](../core/engine.py) |
| **Telegram Markdown parse error (`_`, `*`, `` ` ``, `[`)** | ✅ **Diperbaiki** | Ditambahkan `_escape_markdown()` pada nama kolom & nilai teks di [`core/formatter.py`](../core/formatter.py) |
| Fallback LLM otomatis (Groq / OpenRouter) saat `503` panjang | ⏳ Backlog | Tambah adapter multi-provider |
| Metrik `X-Cache: HIT/MISS` & FinOps hit rate | ⏳ Backlog | Tambah response header & counter |
| Tes integrasi webhook shortcut Telegram | ⏳ Backlog | Tambah di `tests/test_api.py` |
| Thread-safety `TTLQueryCache` (`Lock`) | ⏳ Backlog | Tambah `threading.Lock` jika multi-threaded |
