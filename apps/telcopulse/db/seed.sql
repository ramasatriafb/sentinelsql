-- =============================================================================
-- Telecom Network Analytics Dummy Seed Schema (Fictional Data Only)
-- Safe to execute in Supabase / Neon SQL Editor.
-- =============================================================================

-- 1. ODP Availability
CREATE TABLE IF NOT EXISTS odp_availability (
    id SERIAL PRIMARY KEY,
    region TEXT NOT NULL,
    city TEXT NOT NULL,
    cluster_name TEXT NOT NULL,
    availability_pct NUMERIC(5,2) NOT NULL CHECK (availability_pct >= 0 AND availability_pct <= 100),
    recorded_month DATE NOT NULL
);

-- 2. Network Traffic
CREATE TABLE IF NOT EXISTS network_traffic (
    id SERIAL PRIMARY KEY,
    city TEXT NOT NULL,
    avg_latency_ms NUMERIC(6,2) NOT NULL CHECK (avg_latency_ms >= 0),
    packet_loss_pct NUMERIC(5,2) NOT NULL CHECK (packet_loss_pct >= 0 AND packet_loss_pct <= 100),
    recorded_date DATE NOT NULL
);

-- 3. Site Downtime Logs
CREATE TABLE IF NOT EXISTS site_downtime_logs (
    id SERIAL PRIMARY KEY,
    site_code TEXT NOT NULL,
    city TEXT NOT NULL,
    downtime_minutes INTEGER NOT NULL CHECK (downtime_minutes >= 0),
    root_cause TEXT NOT NULL,
    occurred_at TIMESTAMP NOT NULL
);

-- Reset dummy data on re-run
TRUNCATE TABLE odp_availability, network_traffic, site_downtime_logs RESTART IDENTITY;

-- Seed 36 rows into odp_availability (6 cities x 6 months)
INSERT INTO odp_availability (region, city, cluster_name, availability_pct, recorded_month)
SELECT
    c.region,
    c.city,
    c.cluster_name,
    ROUND((96.50 + ((c.idx * 7 + m.offset_m * 13) % 340) / 100.0)::numeric, 2),
    (DATE '2026-07-01' + (m.offset_m || ' months')::interval)::date
FROM (
    VALUES
        (1, 'Jabodetabek', 'Jakarta',   'JKT-SEL-01'),
        (2, 'Jabodetabek', 'Bekasi',    'BKS-TIM-02'),
        (3, 'West Java',   'Bandung',   'BDG-UTA-01'),
        (4, 'East Java',   'Surabaya',  'SBY-BAR-03'),
        (5, 'Sumatra',     'Medan',     'MDN-PUS-01'),
        (6, 'Sulawesi',    'Makassar',  'MKS-PAN-02')
) AS c(idx, region, city, cluster_name)
CROSS JOIN generate_series(0, 5) AS m(offset_m);

-- Seed 42 rows into network_traffic (6 cities x 7 days)
INSERT INTO network_traffic (city, avg_latency_ms, packet_loss_pct, recorded_date)
SELECT
    c.city,
    ROUND((14.0 + ((c.idx * 11 + d.offset_d * 9) % 380) / 10.0)::numeric, 2),
    ROUND((0.05 + ((c.idx * 3 + d.offset_d * 5) % 140) / 100.0)::numeric, 2),
    DATE '2026-12-20' + d.offset_d
FROM (
    VALUES
        (1, 'Jakarta'),
        (2, 'Bekasi'),
        (3, 'Bandung'),
        (4, 'Surabaya'),
        (5, 'Medan'),
        (6, 'Makassar')
) AS c(idx, city)
CROSS JOIN generate_series(0, 6) AS d(offset_d);

-- Seed 36 rows into site_downtime_logs
INSERT INTO site_downtime_logs (site_code, city, downtime_minutes, root_cause, occurred_at)
SELECT
    c.prefix || '-' || LPAD(((i % 60) + 1)::text, 3, '0'),
    c.city,
    15 + ((i * 37) % 240),
    CASE (i % 4)
        WHEN 0 THEN 'Fiber Cut'
        WHEN 1 THEN 'Power Outage'
        WHEN 2 THEN 'Hardware Fault'
        ELSE 'Scheduled Maintenance'
    END,
    TIMESTAMP '2026-12-01 06:00:00' + ((i * 18) || ' hours')::interval
FROM generate_series(1, 36) AS i
JOIN (
    VALUES
        (0, 'JKT', 'Jakarta'),
        (1, 'BKS', 'Bekasi'),
        (2, 'BDG', 'Bandung'),
        (3, 'SBY', 'Surabaya'),
        (4, 'MDN', 'Medan'),
        (5, 'MKS', 'Makassar')
) AS c(mod_id, prefix, city)
    ON (i % 6) = c.mod_id;

-- =============================================================================
-- Recommended Production Read-Only Role Setup (Uncomment & customize password)
-- =============================================================================
CREATE ROLE read_only_user WITH LOGIN PASSWORD 'REPLACE_WITH_STRONG_PASSWORD';
GRANT CONNECT ON DATABASE postgres TO read_only_user;
GRANT USAGE ON SCHEMA public TO read_only_user;
GRANT SELECT ON odp_availability, network_traffic, site_downtime_logs TO read_only_user;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO read_only_user;
ALTER ROLE read_only_user SET default_transaction_read_only = on;
ALTER ROLE read_only_user SET statement_timeout = '5000';
