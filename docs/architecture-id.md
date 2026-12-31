# Arsitektur & Konsep — Text-to-SQL Network Analytics Bot

![Diagram Arsitektur Text-to-SQL Network Analytics Bot](architecture.jpg)

## 1. Konsep Sederhana
Bayangkan Anda memiliki **asisten analis data jaringan** di Telegram atau REST API.  
Manajer maupun operator tidak perlu menguasai SQL—cukup bertanya dengan bahasa sehari-hari, misalnya:

> *"Kota mana yang punya latency rata-rata tertinggi minggu ini?"*

Sistem kemudian:
1. **Menerjemahkan** pertanyaan menjadi query SQL PostgreSQL.
2. **Memvalidasi keamanannya** agar tidak bisa mengubah atau menghapus data.
3. **Menjalankan query** secara *read-only* dengan batas waktu & jumlah baris.
4. **Merangkum hasil data** menjadi jawaban yang mudah dibaca, lengkap dengan **SQL yang dijalankan**, **kecepatan (`latency_ms`)**, dan **jumlah token AI** yang terpakai.

---

## 2. Alur Kerja End-to-End (5 Tahap)

```mermaid
flowchart LR
    A["1. User Input (REST / Telegram)"] --> B["2. Gemini Structured Output (app/llm_sql.py)"]
    B -->|is_safe = true| C["3. SQL Guardrails (app/guardrails.py)"]
    B -->|is_safe = false| X["Ditolak / Refusal"]
    C -->|Valid & LIMIT <= 100| D["4. PostgreSQL Read-Only (app/db.py)"]
    C -->|Unsafe SQL| Y["Blocked (HTTP 400)"]
    D --> E["5. Synthesis & Telemetry (app/llm_sql.py)"]
```

### Penjelasan Tiap Komponen

1. **Pintu Masuk — [`app/main.py`](../app/main.py)**
   - Menyediakan 3 endpoint berbasis FastAPI `async`/`await`:
     - `GET /health` — mengecek status API dan koneksi PostgreSQL.
     - `POST /api/v1/query` — menerima pertanyaan JSON dan mengembalikan hasil JSON terstruktur.
     - `POST /api/v1/telegram/webhook` — menerima pesan Telegram Bot dan mengirim balasan Markdown.

2. **Penerjemah Bahasa → SQL — [`app/llm_sql.py`](../app/llm_sql.py) & [`app/schemas.py`](../app/schemas.py)**
   - Memaksa Gemini menggunakan **Structured Output (`response_schema=SQLGeneration`)** sehingga selalu menghasilkan JSON dengan 3 field:
     - `sql_query`: query PostgreSQL read-only.
     - `explanation`: alasan singkat (atau alasan penolakan).
     - `is_safe`: `true`/`false` untuk mendeteksi permintaan tulis, *prompt injection*, atau pertanyaan di luar cakupan.
   - *System prompt* memuat skema 3 tabel serta 3 contoh *few-shot* agar query akurat.

3. **Satpam SQL (Guardrails) — [`app/guardrails.py`](../app/guardrails.py)**
   - Output AI **tidak pernah dipercaya 100%**. Sebelum menyentuh database, SQL diperiksa secara deterministik menggunakan `sqlparse`:
     - Menolak query kosong dan komentar (`--`, `/* */`).
     - Menolak multi-statement (`;`) untuk mencegah injeksi seperti `SELECT ...; DROP TABLE ...`.
     - Hanya mengizinkan **`SELECT`** atau **`WITH` (CTE)**.
     - Memblokir kata kunci berbahaya: `DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, `TRUNCATE`, `GRANT`, `REVOKE`, `CREATE`, `EXEC`, `EXECUTE`, `COPY`, `CALL`, `DO`, `MERGE`, `SET`, `VACUUM`, `REINDEX`, `LOCK`, `REPLACE`.
     - Memblokir akses ke katalog sistem (`pg_`, `information_schema`).
     - Otomatis menambahkan atau membatasi **`LIMIT 100`**.

4. **Eksekusi Database Aman — [`app/db.py`](../app/db.py)**
   - Menggunakan **`asyncpg` connection pool** yang ringan dan cepat.
   - Setiap query berjalan di dalam transaksi **`readonly=True`**.
   - Memasang **`SET LOCAL statement_timeout = '5000'`** (maks. 5 detik) agar query berat otomatis dihentikan.
   - Mengonversi tipe `Decimal`, `date`, dan `datetime` ke format aman JSON.

5. **Rangkuman & Telemetri — [`app/llm_sql.py`](../app/llm_sql.py) & [`app/telegram_handler.py`](../app/telegram_handler.py)**
   - Baris hasil database (preview maks. 20 baris) dikirim ke Gemini untuk dirangkum dengan **bahasa yang sama dengan user** dan dilarang mengarang angka.
   - Setiap respons mencantumkan telemetri: `latency_ms`, `input_tokens`, `output_tokens`, `total_tokens`, dan `model_name`.

---

## 3. Skema Data Dummy — [`db/seed.sql`](../db/seed.sql)
Berisi **114 baris data fiktif** telekomunikasi (aman untuk free tier API dan portofolio publik):

| Tabel | Baris | Kolom Utama |
| :--- | ---: | :--- |
| `odp_availability` | 36 | `region`, `city`, `cluster_name`, `availability_pct`, `recorded_month` |
| `network_traffic` | 42 | `city`, `avg_latency_ms`, `packet_loss_pct`, `recorded_date` |
| `site_downtime_logs` | 36 | `site_code`, `city`, `downtime_minutes`, `root_cause`, `occurred_at` |

Dilengkapi contoh SQL untuk membuat role database **`read_only_user`** (hanya izin `SELECT`).

---

## 4. Contoh Perjalanan 1 Pertanyaan
1. **User bertanya:** *"Apa 3 penyebab downtime terlama?"*
2. **Gemini menghasilkan:**
   ```json
   {
     "sql_query": "SELECT root_cause, SUM(downtime_minutes) AS total FROM site_downtime_logs GROUP BY root_cause ORDER BY total DESC LIMIT 3",
     "explanation": "Menjumlahkan durasi downtime per root cause.",
     "is_safe": true
   }
   ```
3. **`guardrails.py` memvalidasi:** 1 statement ✅, dimulai `SELECT` ✅, bebas komentar/DDL/DML ✅, `LIMIT 3 <= 100` ✅ → **Lolos**.
4. **`db.py` mengeksekusi** dalam transaksi *read-only* (< 5 detik) → menghasilkan 3 baris.
5. **Output ke user:** Rangkuman jawaban + potongan SQL yang dijalankan + footer `Rows: 3 | Latency: 850ms | Tokens: 420 | Model: gemini-2.5-flash`.

---

## 5. Keamanan Berlapis (*Defense in Depth*) & Nilai Jual
1. **Lapis AI:** flag `is_safe` dari *structured output* Gemini.
2. **Lapis Kode:** validator deterministik `sqlparse` + suite uji otomatis [`tests/test_guardrails.py`](../tests/test_guardrails.py) (**19 passed in 0.13s**).
3. **Lapis Database:** transaksi `readonly=True`, `statement_timeout = 5s`, dan role `read_only_user`.

Modul **`guardrails.py` + `db.py`** ini sengaja dirancang modular agar mudah diekstrak menjadi **Safe PostgreSQL MCP Server** (open-source tool) pada tahap roadmap berikutnya.

### Catatan Trade-off & Risiko Produksi
- Regex `COMMENT_PATTERN` dan `LIMIT_PATTERN` sangat mudah diaudit, tetapi bisa memicu *false positive* jika string literal mengandung `--` atau kata `LIMIT`. Untuk skala lebih kompleks, pertimbangkan parser AST penuh seperti `sqlglot`.
- Pastikan kolom teks bebas pada database produksi selalu diperlakukan sebagai *untrusted input* saat dikirim kembali ke tahap sintesis jawaban untuk mencegah *indirect prompt injection*.
