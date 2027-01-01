# Tahap 2 — Live Demo & Deploy (`SentinelSQL` + `TelcoPulse AI`)

**Tanggal:** 2027-01-01  
**Status:** Sedang dikerjakan 🚧

## Perubahan Hosting: Render → Hugging Face Spaces (Docker SDK)
Render.com meminta kartu kredit (CC) saat submit untuk akun baru. Karena itu, hosting dipindahkan ke **Hugging Face Spaces (Docker SDK)** yang:
- **100% gratis tanpa kartu kredit**
- Memberi **2 vCPU / 16 GB RAM** gratis
- Mendukung `Dockerfile` langsung (default port **`7860`**)
- Sekaligus memperkuat portofolio publik di `huggingface.co`

[`Dockerfile`](../Dockerfile) sudah disesuaikan ke `PORT=7860` (`${PORT:-7860}`) sehingga tetap kompatibel dengan Hugging Face Spaces, Render, maupun Docker lokal.

---

## Langkah Deploy ke Hugging Face Spaces
1. Login/daftar di **https://huggingface.co** (tanpa CC).
2. Klik **`New Space`**:
   - **Space name:** `sentinelsql`
   - **License:** `mit`
   - **SDK:** **`Docker`** → pilih template **`Blank`**
   - **Visibility:** `Public`
   - **Hardware:** `CPU basic (Free — 2 vCPU · 16 GB)`
3. Di menu Space → **`Settings`** → **`Variables and secrets`**:
   - Tambahkan **Secrets** (dari file `.env` lokal):
     - `GEMINI_API_KEY`
     - `DATABASE_URL`
     - `TELEGRAM_BOT_TOKEN`
     - `TELEGRAM_WEBHOOK_SECRET`
   - Tambahkan **Variables**:
     - `GEMINI_MODEL` = `gemini-3.5-flash-lite`
     - `APP_ENV` = `production`
4. Push repo `sentinelsql` ke remote Hugging Face Space:
   ```powershell
   git remote add hf https://huggingface.co/spaces/USERNAME_HF/sentinelsql
   git push hf main
   ```
   *(Atau tambahkan frontmatter `sdk: docker` + `app_port: 7860` di README Space jika diperlukan oleh HF.)*
5. Tunggu build selesai hingga status **`Running`**.
   - URL publik API Anda berbentuk: `https://USERNAME_HF-sentinelsql.hf.space`
   - Cek kesehatan API: `https://USERNAME_HF-sentinelsql.hf.space/health`

---

## Langkah Setelah Space `Running`
- [ ] **Tes `GET /health`** (pastikan `"status": "ok"` & `"database": "connected"`).
- [ ] **Daftarkan Telegram Webhook** ke `https://USERNAME_HF-sentinelsql.hf.space/api/v1/telegram/webhook` dengan `secret_token` dari `.env`.
- [ ] **Tes chat live di Telegram Bot (`TelcoPulse by SentinelSQL`)** & rekam **Loom demo 60 detik**.
- [ ] **Perbaiki 2 typo kecil** di [`docs/architecture.jpg`](architecture.jpg) (`/ap1/v1/query` → `/api/v1/query`, `"latency_me"` → `"latency_ms"`).
