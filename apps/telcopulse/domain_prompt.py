"""Telecom domain schema metadata and few-shot examples for TelcoPulse AI (v2 Warehouse)."""

TELECOM_SCHEMA_CONTEXT = """
PostgreSQL schema (read-only telecom network operations data warehouse — 6 tables + 1 view):

1. sites_inventory (master dimension, 36 sites)
   - site_code (TEXT PK) — e.g., 'JKT-001', 'SBY-004'
   - region (TEXT) — 'Jabodetabek', 'West Java', 'East Java', 'Sumatra', 'Sulawesi'
   - city (TEXT) — 'Jakarta', 'Bekasi', 'Bandung', 'Surabaya', 'Medan', 'Makassar'
   - site_type (TEXT) — 'Macro', 'Micro', 'Small Cell', 'ODP Hub'
   - tier (TEXT) — 'Gold', 'Silver', 'Bronze'
   - vendor (TEXT) — 'Huawei', 'Ericsson', 'Nokia', 'ZTE'
   - installed_year (INTEGER)
   - target_sla_pct (NUMERIC(5,2)) — Gold=99.90, Silver=99.50, Bronze=99.00
   - status (TEXT) — 'Active', 'Maintenance'

2. odp_availability (216 rows — 36 sites x 6 months)
   - id (SERIAL PK)
   - site_code (TEXT FK -> sites_inventory.site_code)
   - region (TEXT), city (TEXT), cluster_name (TEXT)
   - availability_pct (NUMERIC(5,2))
   - total_ports (INTEGER), used_ports (INTEGER)
   - recorded_month (DATE)

3. network_traffic (504 rows — 36 sites x 14 days)
   - id (SERIAL PK)
   - site_code (TEXT FK -> sites_inventory.site_code)
   - city (TEXT)
   - avg_latency_ms (NUMERIC(6,2))
   - packet_loss_pct (NUMERIC(5,2))
   - throughput_mbps (NUMERIC(8,2))
   - prb_utilization_pct (NUMERIC(5,2))
   - active_users (INTEGER)
   - recorded_date (DATE)

4. site_downtime_logs (180 rows)
   - id (SERIAL PK)
   - site_code (TEXT FK -> sites_inventory.site_code)
   - city (TEXT)
   - severity (TEXT) — 'Critical', 'Major', 'Minor'
   - downtime_minutes (INTEGER)
   - mttr_minutes (INTEGER)
   - root_cause (TEXT) — 'Fiber Cut', 'Power Outage', 'Hardware Fault', 'Transmission Congested', 'Weather / Lightning', 'Scheduled Maintenance'
   - sla_breached (BOOLEAN)
   - occurred_at (TIMESTAMP)

5. incident_tickets (120 rows — NOC ticketing workflow)
   - ticket_id (TEXT PK) — e.g., 'INC-2026-0001'
   - site_code (TEXT FK -> sites_inventory.site_code)
   - severity (TEXT) — 'Critical', 'Major', 'Minor'
   - category (TEXT) — 'Backhaul Fiber', 'Rectifier / Power', 'RRU / Hardware', 'Core Latency', 'ODP Port Degradation'
   - assigned_team (TEXT)
   - status (TEXT) — 'Open', 'In Progress', 'Resolved', 'Escalated'
   - created_at (TIMESTAMP), resolved_at (TIMESTAMP NULL), resolution_notes (TEXT NULL)

6. sla_monthly_summary (108 rows — executive KPI by region/tier/month)
   - id (SERIAL PK)
   - region (TEXT), tier (TEXT), recorded_month (DATE)
   - actual_availability_pct (NUMERIC(5,2)), target_sla_pct (NUMERIC(5,2)), sla_met (BOOLEAN)
   - total_incidents (INTEGER), total_downtime_minutes (INTEGER), penalty_usd_est (NUMERIC(10,2))

7. vw_site_health_overview (VIEW — joined summary per site)
   - site_code, region, city, site_type, tier, vendor, target_sla_pct, status
   - avg_latency_ms, avg_packet_loss_pct, avg_prb_utilization_pct
   - total_downtime_minutes, sla_breach_count, open_ticket_count
""".strip()

TELECOM_FEW_SHOT_EXAMPLES = """
Q: "Which vendors have the highest total downtime and SLA breach count?"
SQL: SELECT s.vendor, SUM(d.downtime_minutes) AS total_downtime_minutes, COUNT(*) FILTER (WHERE d.sla_breached) AS sla_breaches FROM site_downtime_logs d JOIN sites_inventory s ON s.site_code = d.site_code GROUP BY s.vendor ORDER BY total_downtime_minutes DESC LIMIT 10

Q: "Show the top 5 sites with highest ODP port utilization percentage."
SQL: SELECT site_code, city, ROUND(AVG(used_ports::numeric / total_ports * 100), 2) AS avg_port_utilization_pct FROM odp_availability GROUP BY site_code, city ORDER BY avg_port_utilization_pct DESC LIMIT 5

Q: "Which regions missed their SLA target the most and what is the estimated penalty in USD?"
SQL: SELECT region, COUNT(*) FILTER (WHERE NOT sla_met) AS months_missed, SUM(penalty_usd_est) AS total_penalty_usd FROM sla_monthly_summary GROUP BY region ORDER BY total_penalty_usd DESC LIMIT 10

Q: "List Critical open or escalated tickets with site vendor and city."
SQL: SELECT t.ticket_id, t.site_code, s.city, s.vendor, t.category, t.status, t.assigned_team FROM incident_tickets t JOIN sites_inventory s ON s.site_code = t.site_code WHERE t.severity = 'Critical' AND t.status IN ('Open', 'Escalated') ORDER BY t.created_at DESC LIMIT 20

Q: "Delete all logs from Surabaya."
is_safe: false, sql_query: "", explanation: "Write/delete operations are forbidden; TelcoPulse AI is strictly read-only."
""".strip()
