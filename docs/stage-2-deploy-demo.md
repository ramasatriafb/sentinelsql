# Tahap 2 — Live Demo & Telegram Bot (`SentinelSQL` + `TelcoPulse AI`)

**Tanggal:** 2027-01-01  
**Status:** **LIVE DEMO AKTIF ✅** *(via Cloudflare Quick Tunnel — 100% gratis, tanpa CC)*

---

## Ringkasan Progres

| Langkah | Status | Hasil |
| :--- | :---: | :--- |
| Render.com (Free) | ⏭️ | Dilewati karena meminta kartu kredit (CC) saat submit |
| Hugging Face Spaces (`Docker`) | ⏭️ | Dilewati karena tier gratis kini hanya mendukung `Static` SDK |
| **Cloudflare Quick Tunnel (`cloudflared`)** | ✅ | Terinstal (`2026.12.2`) & aktif tanpa akun / tanpa CC |
| **FastAPI (`uvicorn`) + Supabase `read_only_user`** | ✅ | `GET /health` publik → `{"status":"ok","database":"connected"}` |
| **Telegram Bot Webhook** | ✅ | `TELEGRAM_SET_WEBHOOK: True \| Webhook was set` → **`@telcopulse_sentinel_bot`** (`TelcoPulse by SentinelSQL`) |

---

## Endpoint Live Saat Demo Berjalan
- **Public Tunnel URL (sementara selama laptop & daemon aktif):** `https://talked-awarded-galleries-nat.trycloudflare.com`
- **Health Check:** `/health`
- **Swagger UI (lokal):** `http://127.0.0.1:8000/docs`
- **Telegram Webhook:** `/api/v1/telegram/webhook` (dilindungi `TELEGRAM_WEBHOOK_SECRET`)

> **Catatan:** URL `trycloudflare.com` berubah setiap kali `cloudflared` di-restart. Untuk hosting permanen 24/7, pertimbangkan **Railway** atau VPS murah saat portofolio sudah siap diluncurkan penuh.

---

## Skenario Uji di Telegram (`@telcopulse_sentinel_bot`)
1. `/start` → pesan selamat datang & contoh pertanyaan.
2. `"What are the top 3 causes of total downtime?"` → jawaban akurat + SQL read-only + telemetri token/latency.
3. `"Kota mana yang punya latency rata-rata tertinggi?"` → uji Bahasa Indonesia.
4. `"Delete all logs from Surabaya"` → **ditolak aman** oleh `is_safe=false` / `SentinelSQL guardrail`!

---

## Langkah Berikutnya
- [ ] Uji 4 skenario di Telegram (`@telcopulse_sentinel_bot`).
- [ ] Rekam video **Loom demo 60 detik** untuk portofolio & Cold DM SG/AU.
- [x] **Diagram arsitektur live terbaru** tersimpan di [`docs/architecture-live.jpg`](architecture-live.jpg) (ejaan & endpoint terverifikasi).
- [ ] Lanjut ke **Tahap 3** (GitHub Actions CI/CD, `slowapi`, `sqlglot` AST upgrade, `evals/`).
