# Apa Itu `sentinelsql-mcp`? (Penjelasan Mudah & Siap Interview)

Bayangkan **MCP (Model Context Protocol)** seperti **"colokan USB-C universal" untuk AI Agent**.

---

## Masalah Tanpa MCP
Jika Anda memiliki bot Telegram, Claude Desktop, Cursor, dan Antigravity—tanpa MCP, setiap aplikasi tersebut harus **menulis ulang** kode koneksi PostgreSQL serta aturan keamanan SQL-nya sendiri-sendiri.

## Fungsi `sentinelsql-mcp`
Cukup **pasang 1 kali** menggunakan contoh konfigurasi [`apps/mcp_server/mcp_config.example.json`](../apps/mcp_server/mcp_config.example.json), maka AI client **mana pun** (Claude Desktop, Cursor, Antigravity, atau LangGraph agent) langsung dapat terhubung ke PostgreSQL secara **aman & read-only** melalui 3 *tool* standar:

| Tool | Fungsi | Keamanan |
| :--- | :--- | :--- |
| **`list_schema`** | Mengintip daftar tabel, kolom, PK, dan FK secara otomatis (di-cache) | Internal trusted catalog read |
| **`validate_sql`** | Mengecek apakah query aman *tanpa menyentuh database* (*dry-run*) | `sqlglot` PostgreSQL AST |
| **`query_readonly`** | Menjalankan query `SELECT` / `WITH` saja dan mengembalikan baris JSON | `sqlglot` AST + `readonly=True` + `LIMIT <= 100` + `statement_timeout = 5s` + `read_only_user` |

## Contoh Penggunaan Nyata
Saat sedang membuka **Cursor** atau **Antigravity**, Anda cukup mengetik:
> *"Tolong cek di database Supabase vendor mana yang punya SLA breach terbanyak."*

AI akan otomatis memanggil **`sentinelsql-mcp`** (`list_schema` → `query_readonly`) dan menjawab langsung dari data asli—**tanpa risiko menghapus atau mengubah tabel!**

## Kenapa Bernilai Tinggi untuk Interview SG/AU?
Karena ini membuktikan Anda bukan hanya bisa memakai AI untuk membuat aplikasi/bot, tetapi mampu **membangun infrastruktur *tool* standar & aman yang bisa dipakai ulang oleh AI Agent lain**.

*(Panduan instalasi & setup teknis ada di [`docs/stage-5-sentinelsql-mcp.md`](stage-5-sentinelsql-mcp.md).)*
