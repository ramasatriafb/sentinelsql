# Model Data Dummy v2 — `TelcoPulse AI` Warehouse

![ER Diagram TelcoPulse AI Warehouse v2](schema-erd-v2.jpg)

File SQL: [`apps/telcopulse/db/seed_v2.sql`](../apps/telcopulse/db/seed_v2.sql)  
Schema Prompt: [`apps/telcopulse/domain_prompt.py`](../apps/telcopulse/domain_prompt.py)

## Kenapa Naik ke Model Star/Relational?
Sebelumnya (`seed.sql` v1) hanya memiliki 3 tabel datar (114 baris). Versi **v2** menggunakan **6 tabel ternormalisasi + 1 analytical view (~1.164 baris)** yang tetap ringan (< 500 KB di Supabase free tier), deterministik (`generate_series`), dan siap untuk pertanyaan **multi-table `JOIN`, `CTE`, `FILTER`, SLA, dan KPI telko nyata**.

## Ringkasan Tabel & View

| Nama | Jenis | Jumlah Baris | Kegunaan Utama |
| :--- | :---: | ---: | :--- |
| `sites_inventory` | Dimension | **36** | Master site (`tier`, `vendor`, `site_type`, `target_sla_pct`, `status`) |
| `odp_availability` | Fact | **216** | Ketersediaan bulanan + utilisasi port ODP (`used_ports / total_ports`) |
| `network_traffic` | Fact | **504** | Latency, packet loss, throughput, `prb_utilization_pct`, `active_users` |
| `site_downtime_logs` | Fact | **180** | Severity, `mttr_minutes`, `root_cause`, flag `sla_breached` |
| `incident_tickets` | Fact | **120** | Alur tiket NOC (`Open`, `In Progress`, `Resolved`, `Escalated`) |
| `sla_monthly_summary` | Summary | **108** | Pencapaian SLA per region/tier/bulan & estimasi penalti USD |
| `vw_site_health_overview` | View | **36** | Ringkasan eksekutif kesehatan tiap site (hasil JOIN 4 tabel) |

## Contoh Pertanyaan Kompleks yang Bisa Dicoba di Telegram / Swagger
- *"Vendor mana yang punya total downtime & jumlah SLA breach tertinggi?"*
- *"Tampilkan 5 site dengan utilisasi port ODP tertinggi."*
- *"Region mana yang paling sering gagal SLA dan berapa total estimasi penalti USD-nya?"*
- *"Daftar tiket Critical yang masih Open atau Escalated beserta kota dan vendor-nya."*
- *"Site Gold mana yang sedang aktif tapi punya rata-rata PRB utilization di atas 75%?"*

## Cara Mengaktifkan di Supabase
1. Buka **Supabase Dashboard → SQL Editor → New query**.
2. Copy seluruh isi [`apps/telcopulse/db/seed_v2.sql`](../apps/telcopulse/db/seed_v2.sql) → klik **Run**.
3. Pastikan bagian paling bawah (disable RLS + `GRANT SELECT ... TO read_only_user`) ikut dijalankan.
4. Uji dari lokal atau Telegram `@telcopulse_sentinel_bot`!
