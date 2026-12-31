"""Telecom domain schema metadata and few-shot examples for TelcoPulse AI."""

TELECOM_SCHEMA_CONTEXT = """
PostgreSQL schema (read-only telecom analytics tables):

1. odp_availability
   - id (SERIAL PRIMARY KEY)
   - region (TEXT) — e.g., 'Jabodetabek', 'West Java', 'East Java', 'Sumatra'
   - city (TEXT) — e.g., 'Jakarta', 'Bandung', 'Surabaya', 'Medan'
   - cluster_name (TEXT)
   - availability_pct (NUMERIC(5,2)) — percentage 0.00 to 100.00
   - recorded_month (DATE) — first day of month

2. network_traffic
   - id (SERIAL PRIMARY KEY)
   - city (TEXT)
   - avg_latency_ms (NUMERIC(6,2))
   - packet_loss_pct (NUMERIC(5,2))
   - recorded_date (DATE)

3. site_downtime_logs
   - id (SERIAL PRIMARY KEY)
   - site_code (TEXT) — e.g., 'SBY-042'
   - city (TEXT)
   - downtime_minutes (INTEGER)
   - root_cause (TEXT) — e.g., 'Fiber Cut', 'Power Outage', 'Hardware Fault', 'Scheduled Maintenance'
   - occurred_at (TIMESTAMP)
""".strip()

TELECOM_FEW_SHOT_EXAMPLES = """
Q: "Which 5 cities have the lowest average ODP availability?"
SQL: SELECT city, ROUND(AVG(availability_pct), 2) AS avg_availability FROM odp_availability GROUP BY city ORDER BY avg_availability ASC LIMIT 5

Q: "Show total downtime minutes by root cause."
SQL: SELECT root_cause, SUM(downtime_minutes) AS total_downtime_minutes FROM site_downtime_logs GROUP BY root_cause ORDER BY total_downtime_minutes DESC LIMIT 100

Q: "Delete all logs from Surabaya."
is_safe: false, sql_query: "", explanation: "Write/delete operations are forbidden; TelcoPulse AI is strictly read-only."
""".strip()
