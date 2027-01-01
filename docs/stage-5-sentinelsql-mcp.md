# Tahap 5 — `sentinelsql-mcp` (Safe PostgreSQL MCP Server)

**Tanggal:** 2027-01-01  
**Branch:** `stage/05-sentinelsql-mcp` → merged ke `main`  
**Versi:** **`v0.5.0`**  
**Status:** **SELESAI & TERVERIFIKASI (`39 passed`) ✅**

---

## Kenapa Ini Nilai Jual Besar (SG/AU)?
Alih-alih hanya membuat aplikasi demo, `core/` (`sqlglot` AST guardrails, `asyncpg` read-only pool, auto schema introspector) kini dibungkus menjadi **Model Context Protocol (MCP) Server** standar — sehingga AI client mana pun (**Claude Desktop, Cursor, atau Google Antigravity**) dapat melakukan query PostgreSQL secara **read-only & aman**!

## 3 Tool MCP yang Disediakan ([`apps/mcp_server/server.py`](../apps/mcp_server/server.py))
| Tool | Fungsi | Keamanan |
| :--- | :--- | :--- |
| `list_schema(schema_name="public")` | Menginspeksi tabel, kolom, PK, & FK secara otomatis (di-cache) | Internal trusted catalog read |
| `validate_sql(sql, max_rows=100)` | *Dry-run* validasi SQL tanpa menyentuh DB | `sqlglot` PostgreSQL AST |
| `query_readonly(sql, max_rows=100, timeout_ms=5000)` | Validasi ketat + eksekusi query read-only | `sqlglot` AST + `readonly=True` + `statement_timeout` |

## Cara Memasang di Claude Desktop / Cursor / Antigravity
1. Install extra MCP:
   ```powershell
   pip install -e ".[mcp]"
   ```
2. Salin konfigurasi dari [`apps/mcp_server/mcp_config.example.json`](../apps/mcp_server/mcp_config.example.json) ke konfigurasi MCP client Anda, lalu ganti `DATABASE_URL` dengan role **`read_only_user`**.
3. Jalankan manual (opsional):
   ```powershell
   python -m apps.mcp_server.server
   ```

## Hasil Verifikasi
- **`pytest -v`:** **`39 passed`** (`22` AST guardrails + `7` FinOps + `5` API/retry/introspector + `5` MCP tool tests).
- Query `DROP TABLE` ditolak **sebelum** menyentuh pool database (`mock_pool.assert_not_awaited()`).
