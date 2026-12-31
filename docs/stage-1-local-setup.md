# Tahap 1 — Jalan Lokal & Rapikan Repo (`SentinelSQL` + `TelcoPulse AI`)

**Tanggal:** 2026-12-31 – 2027-01-01  
**Lokasi Repo:** `C:\Users\ramas\projectmaster\sentinelsql`  
**Status:** **LULUS END-TO-END ✅** *(tinggal commit pertama & push ke GitHub)*

---

## Ringkasan Progres

| # | Langkah | Status | Hasil Verifikasi |
| :--- | :--- | :---: | :--- |
| 1 | Buat `.venv` lokal & hapus folder lama | ✅ | `.venv` dibuat di `projectmaster\sentinelsql\.venv`; folder lama `C:\Users\ramas\text-to-sql-network-bot` dihapus |
| 1b | Install `requirements.txt` & jalankan `pytest` | ✅ | Seluruh dependensi terinstal → **`19 passed in 0.12s`** |
| 2 | Setup `.env` (`GEMINI_API_KEY` + `GEMINI_MODEL`) | ✅ | Terhubung ke **Google AI Studio (`gemini-3.5-flash-lite`)** |
| 3 | Setup Supabase PostgreSQL (`seed.sql` + `read_only_user`) | ✅ | Host `aws-0-eu-west-1.pooler.supabase.com:5432`, user **`read_only_user`**, data: `odp_availability` (**36**), `network_traffic` (**42**), `site_downtime_logs` (**36**); **`DELETE` diblokir (`ReadOnlySQLTransactionError`)** |
| 4 | Tes end-to-end live pipeline | ✅ | `is_safe: True`, `row_count: 3`, jawaban akurat + telemetri lengkap |
| 5 | Tes build Docker image | ✅ | `docker build -t sentinelsql-telcopulse .` → berhasil (`exit code 0`), image `sentinelsql-telcopulse:latest` |
| 6 | Inisialisasi Git & cek keamanan `.env` | ⏳ | `git init` selesai & `.env` terkonfirmasi di-ignore (`.gitignore:2:.env`); tinggal commit pertama & push ke GitHub |

---

## Bukti Hasil Tes End-to-End Live

Pertanyaan: `"What are the top 3 causes of total downtime?"`

```text
Connected! current_user = read_only_user
  odp_availability: 36 rows
  network_traffic: 42 rows
  site_downtime_logs: 36 rows
  PASS: DELETE blocked => ReadOnlySQLTransactionError

=== LIVE END-TO-END TEST ===
is_safe: True
executed_sql: SELECT root_cause, SUM(downtime_minutes) AS total_downtime_minutes FROM site_downtime_logs GROUP BY root_cause ORDER BY total_downtime_minutes DESC LIMIT 3
row_count: 3
rows: [
  {'root_cause': 'Fiber Cut', 'total_downtime_minutes': 1275},
  {'root_cause': 'Scheduled Maintenance', 'total_downtime_minutes': 1182},
  {'root_cause': 'Hardware Fault', 'total_downtime_minutes': 1089}
]
answer: The top 3 causes of total downtime are:
  1. Fiber Cut: 1,275 minutes
  2. Scheduled Maintenance: 1,182 minutes
  3. Hardware Fault: 1,089 minutes
telemetry: {'latency_ms': 7469.32, 'input_tokens': 822, 'output_tokens': 142, 'total_tokens': 964, 'model_name': 'gemini-3.5-flash-lite'}
```

---

## Catatan Temuan & Perbaikan selama Tahap 1
1. **Model Gemini diperbarui:** `gemini-2.5-flash` mengembalikan `404` untuk akun baru di Google AI Studio → default diubah ke **`gemini-3.5-flash-lite`** di `.env`, `.env.example`, `apps/telcopulse/config.py`, dan `core/engine.py`.
2. **Supabase Session Pooler & `read_only_user`:**
   - Wajib memakai **Session Pooler** (IPv4, port `5432`) dengan format username `read_only_user.<PROJECT_REF>`.
   - Gunakan password huruf & angka saja agar tidak bentrok dengan parser URI `asyncpg`.
   - RLS (*Row Level Security*) di 3 tabel dummy dimatikan (atau diberi policy `SELECT`) agar `read_only_user` dapat membaca barisnya.
   - Hak tulis berhasil ditolak langsung di level PostgreSQL (`ReadOnlySQLTransactionError`).

---

## Cara Menjalankan Server Lokal Kapan Saja
```powershell
cd C:\Users\ramas\projectmaster\sentinelsql
.venv\Scripts\uvicorn.exe apps.telcopulse.main:app --reload
# Buka Swagger UI di http://localhost:8000/docs
```

## Langkah Penutup Tahap 1
- Buat commit pertama & push ke GitHub (pastikan `.env` tidak pernah ikut ter-commit).
- Lanjut ke **Tahap 2** (Telegram Bot, Render.com deploy, video demo Loom 60 detik, dan perbaikan typo di `docs/architecture.jpg`).
