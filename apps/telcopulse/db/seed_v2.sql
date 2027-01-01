-- =============================================================================
-- TelcoPulse AI — Enterprise Telecom Dummy Data Warehouse (v2)
-- Fictional data ONLY (~1,164 rows across 6 normalized tables + 1 view).
-- Backwards-compatible with v1 table names & safe for Supabase SQL Editor.
-- =============================================================================

-- Clean drop order (view first, then child facts, then dimension)
DROP VIEW IF EXISTS vw_site_health_overview;
DROP TABLE IF EXISTS incident_tickets;
DROP TABLE IF EXISTS sla_monthly_summary;
DROP TABLE IF EXISTS site_downtime_logs;
DROP TABLE IF EXISTS network_traffic;
DROP TABLE IF EXISTS odp_availability;
DROP TABLE IF EXISTS sites_inventory;

-- -----------------------------------------------------------------------------
-- 1. DIMENSION: sites_inventory (36 sites)
-- -----------------------------------------------------------------------------
CREATE TABLE sites_inventory (
    site_code TEXT PRIMARY KEY,
    region TEXT NOT NULL,
    city TEXT NOT NULL,
    site_type TEXT NOT NULL CHECK (site_type IN ('Macro', 'Micro', 'Small Cell', 'ODP Hub')),
    tier TEXT NOT NULL CHECK (tier IN ('Gold', 'Silver', 'Bronze')),
    vendor TEXT NOT NULL CHECK (vendor IN ('Huawei', 'Ericsson', 'Nokia', 'ZTE')),
    installed_year INTEGER NOT NULL CHECK (installed_year BETWEEN 2015 AND 2026),
    target_sla_pct NUMERIC(5,2) NOT NULL CHECK (target_sla_pct BETWEEN 95.00 AND 100.00),
    status TEXT NOT NULL CHECK (status IN ('Active', 'Maintenance'))
);

INSERT INTO sites_inventory (site_code, region, city, site_type, tier, vendor, installed_year, target_sla_pct, status)
SELECT
    c.prefix || '-' || LPAD(n.site_num::text, 3, '0'),
    c.region,
    c.city,
    CASE ((c.idx + n.site_num) % 4)
        WHEN 0 THEN 'Macro'
        WHEN 1 THEN 'Micro'
        WHEN 2 THEN 'Small Cell'
        ELSE 'ODP Hub'
    END,
    CASE (n.site_num % 3)
        WHEN 1 THEN 'Gold'
        WHEN 2 THEN 'Silver'
        ELSE 'Bronze'
    END,
    CASE ((c.idx * 2 + n.site_num) % 4)
        WHEN 0 THEN 'Huawei'
        WHEN 1 THEN 'Ericsson'
        WHEN 2 THEN 'Nokia'
        ELSE 'ZTE'
    END,
    2017 + ((c.idx + n.site_num * 3) % 10),
    CASE (n.site_num % 3)
        WHEN 1 THEN 99.90
        WHEN 2 THEN 99.50
        ELSE 99.00
    END,
    CASE WHEN (c.idx = 4 AND n.site_num = 6) OR (c.idx = 5 AND n.site_num = 4) THEN 'Maintenance' ELSE 'Active' END
FROM (
    VALUES
        (1, 'JKT', 'Jabodetabek', 'Jakarta'),
        (2, 'BKS', 'Jabodetabek', 'Bekasi'),
        (3, 'BDG', 'West Java',   'Bandung'),
        (4, 'SBY', 'East Java',   'Surabaya'),
        (5, 'MDN', 'Sumatra',     'Medan'),
        (6, 'MKS', 'Sulawesi',    'Makassar')
) AS c(idx, prefix, region, city)
CROSS JOIN generate_series(1, 6) AS n(site_num);

-- -----------------------------------------------------------------------------
-- 2. FACT: odp_availability (216 rows = 36 sites x 6 months)
-- -----------------------------------------------------------------------------
CREATE TABLE odp_availability (
    id SERIAL PRIMARY KEY,
    site_code TEXT NOT NULL REFERENCES sites_inventory(site_code),
    region TEXT NOT NULL,
    city TEXT NOT NULL,
    cluster_name TEXT NOT NULL,
    availability_pct NUMERIC(5,2) NOT NULL CHECK (availability_pct BETWEEN 0 AND 100),
    total_ports INTEGER NOT NULL CHECK (total_ports > 0),
    used_ports INTEGER NOT NULL CHECK (used_ports >= 0 AND used_ports <= total_ports),
    recorded_month DATE NOT NULL
);

INSERT INTO odp_availability (site_code, region, city, cluster_name, availability_pct, total_ports, used_ports, recorded_month)
SELECT
    s.site_code,
    s.region,
    s.city,
    s.site_code || '-ODP',
    ROUND((
        CASE s.tier WHEN 'Gold' THEN 98.80 WHEN 'Silver' THEN 97.90 ELSE 96.80 END
        + (((ascii(substring(s.site_code, 1, 1)) + m.offset_m * 17 + right(s.site_code, 2)::int * 11) % 120) / 100.0)
    )::numeric, 2),
    CASE (right(s.site_code, 1)::int % 3) WHEN 0 THEN 16 WHEN 1 THEN 32 ELSE 64 END AS total_ports,
    GREATEST(
        4,
        LEAST(
            CASE (right(s.site_code, 1)::int % 3) WHEN 0 THEN 16 WHEN 1 THEN 32 ELSE 64 END,
            ROUND(
                (CASE (right(s.site_code, 1)::int % 3) WHEN 0 THEN 16 WHEN 1 THEN 32 ELSE 64 END)
                * (0.45 + (((m.offset_m * 13 + right(s.site_code, 2)::int * 7) % 50) / 100.0))
            )::int
        )
    ),
    (DATE '2026-07-01' + (m.offset_m || ' months')::interval)::date
FROM sites_inventory s
CROSS JOIN generate_series(0, 5) AS m(offset_m);

-- -----------------------------------------------------------------------------
-- 3. FACT: network_traffic (504 rows = 36 sites x 14 days)
-- -----------------------------------------------------------------------------
CREATE TABLE network_traffic (
    id SERIAL PRIMARY KEY,
    site_code TEXT NOT NULL REFERENCES sites_inventory(site_code),
    city TEXT NOT NULL,
    avg_latency_ms NUMERIC(6,2) NOT NULL CHECK (avg_latency_ms >= 0),
    packet_loss_pct NUMERIC(5,2) NOT NULL CHECK (packet_loss_pct BETWEEN 0 AND 100),
    throughput_mbps NUMERIC(8,2) NOT NULL CHECK (throughput_mbps >= 0),
    prb_utilization_pct NUMERIC(5,2) NOT NULL CHECK (prb_utilization_pct BETWEEN 0 AND 100),
    active_users INTEGER NOT NULL CHECK (active_users >= 0),
    recorded_date DATE NOT NULL
);

INSERT INTO network_traffic (site_code, city, avg_latency_ms, packet_loss_pct, throughput_mbps, prb_utilization_pct, active_users, recorded_date)
SELECT
    s.site_code,
    s.city,
    ROUND((12.0 + ((ascii(substring(s.site_code, 2, 1)) * 3 + d.offset_d * 11 + right(s.site_code, 2)::int * 7) % 420) / 10.0)::numeric, 2),
    ROUND((0.02 + ((d.offset_d * 9 + right(s.site_code, 2)::int * 13) % 190) / 100.0)::numeric, 2),
    ROUND((120.0 + ((ascii(substring(s.site_code, 1, 1)) + d.offset_d * 19 + right(s.site_code, 2)::int * 23) % 680))::numeric, 2),
    ROUND((32.0 + ((d.offset_d * 17 + right(s.site_code, 2)::int * 14) % 64))::numeric, 2),
    180 + ((d.offset_d * 37 + right(s.site_code, 2)::int * 53) % 1800),
    DATE '2026-12-18' + d.offset_d
FROM sites_inventory s
CROSS JOIN generate_series(0, 13) AS d(offset_d);

-- -----------------------------------------------------------------------------
-- 4. FACT: site_downtime_logs (180 rows)
-- -----------------------------------------------------------------------------
CREATE TABLE site_downtime_logs (
    id SERIAL PRIMARY KEY,
    site_code TEXT NOT NULL REFERENCES sites_inventory(site_code),
    city TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('Critical', 'Major', 'Minor')),
    downtime_minutes INTEGER NOT NULL CHECK (downtime_minutes >= 0),
    mttr_minutes INTEGER NOT NULL CHECK (mttr_minutes >= 0),
    root_cause TEXT NOT NULL,
    sla_breached BOOLEAN NOT NULL,
    occurred_at TIMESTAMP NOT NULL
);

INSERT INTO site_downtime_logs (site_code, city, severity, downtime_minutes, mttr_minutes, root_cause, sla_breached, occurred_at)
SELECT
    s.site_code,
    s.city,
    CASE
        WHEN (i % 5) = 0 THEN 'Critical'
        WHEN (i % 3) = 0 THEN 'Major'
        ELSE 'Minor'
    END AS severity,
    (15 + ((i * 37) % 280)) AS downtime_minutes,
    (10 + ((i * 29) % 210)) AS mttr_minutes,
    CASE (i % 6)
        WHEN 0 THEN 'Fiber Cut'
        WHEN 1 THEN 'Power Outage'
        WHEN 2 THEN 'Hardware Fault'
        WHEN 3 THEN 'Transmission Congested'
        WHEN 4 THEN 'Weather / Lightning'
        ELSE 'Scheduled Maintenance'
    END AS root_cause,
    ((15 + ((i * 37) % 280)) > CASE s.tier WHEN 'Gold' THEN 90 WHEN 'Silver' THEN 150 ELSE 210 END) AS sla_breached,
    TIMESTAMP '2026-09-01 04:00:00' + ((i * 14) || ' hours')::interval
FROM (
    SELECT i, row_number() OVER () AS rn
    FROM generate_series(1, 180) AS i
) g
JOIN (
    SELECT site_code, city, tier, row_number() OVER (ORDER BY site_code) AS s_rn
    FROM sites_inventory
) s
    ON ((g.rn - 1) % 36) + 1 = s.s_rn;

-- -----------------------------------------------------------------------------
-- 5. FACT: incident_tickets (120 rows — NOC ticketing workflow)
-- -----------------------------------------------------------------------------
CREATE TABLE incident_tickets (
    ticket_id TEXT PRIMARY KEY,
    site_code TEXT NOT NULL REFERENCES sites_inventory(site_code),
    severity TEXT NOT NULL CHECK (severity IN ('Critical', 'Major', 'Minor')),
    category TEXT NOT NULL,
    assigned_team TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('Open', 'In Progress', 'Resolved', 'Escalated')),
    created_at TIMESTAMP NOT NULL,
    resolved_at TIMESTAMP NULL,
    resolution_notes TEXT NULL
);

INSERT INTO incident_tickets (ticket_id, site_code, severity, category, assigned_team, status, created_at, resolved_at, resolution_notes)
SELECT
    'INC-2026-' || LPAD(i::text, 4, '0'),
    s.site_code,
    CASE WHEN (i % 5) = 0 THEN 'Critical' WHEN (i % 3) = 0 THEN 'Major' ELSE 'Minor' END,
    CASE (i % 5)
        WHEN 0 THEN 'Backhaul Fiber'
        WHEN 1 THEN 'Rectifier / Power'
        WHEN 2 THEN 'RRU / Hardware'
        WHEN 3 THEN 'Core Latency'
        ELSE 'ODP Port Degradation'
    END,
    CASE (i % 4)
        WHEN 0 THEN 'NOC Core Team'
        WHEN 1 THEN 'Field Ops Jabodetabek'
        WHEN 2 THEN 'Field Ops Regional'
        ELSE 'Vendor Escalation'
    END,
    CASE
        WHEN (i % 10) IN (0, 1) THEN 'Open'
        WHEN (i % 10) = 2 THEN 'In Progress'
        WHEN (i % 10) = 3 THEN 'Escalated'
        ELSE 'Resolved'
    END,
    TIMESTAMP '2026-10-01 08:00:00' + ((i * 17) || ' hours')::interval,
    CASE
        WHEN (i % 10) IN (0, 1, 2, 3) THEN NULL
        ELSE TIMESTAMP '2026-10-01 08:00:00' + ((i * 17 + 2 + (i % 8)) || ' hours')::interval
    END,
    CASE
        WHEN (i % 10) IN (0, 1, 2, 3) THEN NULL
        ELSE 'Replaced faulty module and verified link stability for 30 minutes.'
    END
FROM generate_series(1, 120) AS i
JOIN (
    SELECT site_code, row_number() OVER (ORDER BY site_code) AS s_rn
    FROM sites_inventory
) s
    ON ((i - 1) % 36) + 1 = s.s_rn;

-- -----------------------------------------------------------------------------
-- 6. SUMMARY FACT: sla_monthly_summary (108 rows = 6 regions x 6 months x 3 tiers)
-- -----------------------------------------------------------------------------
CREATE TABLE sla_monthly_summary (
    id SERIAL PRIMARY KEY,
    region TEXT NOT NULL,
    tier TEXT NOT NULL CHECK (tier IN ('Gold', 'Silver', 'Bronze')),
    recorded_month DATE NOT NULL,
    actual_availability_pct NUMERIC(5,2) NOT NULL,
    target_sla_pct NUMERIC(5,2) NOT NULL,
    sla_met BOOLEAN NOT NULL,
    total_incidents INTEGER NOT NULL,
    total_downtime_minutes INTEGER NOT NULL,
    penalty_usd_est NUMERIC(10,2) NOT NULL
);

INSERT INTO sla_monthly_summary (
    region, tier, recorded_month, actual_availability_pct, target_sla_pct,
    sla_met, total_incidents, total_downtime_minutes, penalty_usd_est
)
SELECT
    r.region,
    t.tier,
    (DATE '2026-07-01' + (m.offset_m || ' months')::interval)::date,
    ROUND((
        CASE t.tier WHEN 'Gold' THEN 99.65 WHEN 'Silver' THEN 99.25 ELSE 98.80 END
        + (((r.r_idx * 7 + m.offset_m * 11 + t.t_idx * 5) % 50) - 20) / 100.0
    )::numeric, 2) AS actual_avail,
    t.target_sla,
    (
        ROUND((
            CASE t.tier WHEN 'Gold' THEN 99.65 WHEN 'Silver' THEN 99.25 ELSE 98.80 END
            + (((r.r_idx * 7 + m.offset_m * 11 + t.t_idx * 5) % 50) - 20) / 100.0
        )::numeric, 2) >= t.target_sla
    ) AS sla_met,
    2 + ((r.r_idx * 3 + m.offset_m * 2 + t.t_idx) % 14),
    40 + ((r.r_idx * 31 + m.offset_m * 29 + t.t_idx * 19) % 420),
    CASE
        WHEN ROUND((
            CASE t.tier WHEN 'Gold' THEN 99.65 WHEN 'Silver' THEN 99.25 ELSE 98.80 END
            + (((r.r_idx * 7 + m.offset_m * 11 + t.t_idx * 5) % 50) - 20) / 100.0
        )::numeric, 2) < t.target_sla
        THEN ROUND(((100 + ((r.r_idx * 130 + m.offset_m * 75) % 900)) * CASE t.tier WHEN 'Gold' THEN 2.0 WHEN 'Silver' THEN 1.2 ELSE 0.6 END)::numeric, 2)
        ELSE 0.00
    END
FROM (
    VALUES
        (1, 'Jabodetabek'),
        (2, 'West Java'),
        (3, 'East Java'),
        (4, 'Sumatra'),
        (5, 'Sulawesi'),
        (6, 'Kalimantan')
) AS r(r_idx, region)
CROSS JOIN (
    VALUES
        (1, 'Gold',   99.90),
        (2, 'Silver', 99.50),
        (3, 'Bronze', 99.00)
) AS t(t_idx, tier, target_sla)
CROSS JOIN generate_series(0, 5) AS m(offset_m);

-- -----------------------------------------------------------------------------
-- 7. INDEXES (Realistic Query Performance)
-- -----------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_odp_site_month ON odp_availability(site_code, recorded_month);
CREATE INDEX IF NOT EXISTS idx_traffic_site_date ON network_traffic(site_code, recorded_date);
CREATE INDEX IF NOT EXISTS idx_downtime_site_time ON site_downtime_logs(site_code, occurred_at);
CREATE INDEX IF NOT EXISTS idx_tickets_status_sev ON incident_tickets(status, severity);
CREATE INDEX IF NOT EXISTS idx_sla_region_month ON sla_monthly_summary(region, recorded_month);

-- -----------------------------------------------------------------------------
-- 8. EXECUTIVE VIEW: vw_site_health_overview
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_site_health_overview AS
SELECT
    s.site_code,
    s.region,
    s.city,
    s.site_type,
    s.tier,
    s.vendor,
    s.target_sla_pct,
    s.status,
    ROUND(AVG(nt.avg_latency_ms), 2) AS avg_latency_ms,
    ROUND(AVG(nt.packet_loss_pct), 2) AS avg_packet_loss_pct,
    ROUND(AVG(nt.prb_utilization_pct), 2) AS avg_prb_utilization_pct,
    COALESCE(dt.total_downtime_minutes, 0) AS total_downtime_minutes,
    COALESCE(dt.sla_breach_count, 0) AS sla_breach_count,
    COALESCE(tk.open_ticket_count, 0) AS open_ticket_count
FROM sites_inventory s
LEFT JOIN network_traffic nt ON nt.site_code = s.site_code
LEFT JOIN (
    SELECT
        site_code,
        SUM(downtime_minutes) AS total_downtime_minutes,
        COUNT(*) FILTER (WHERE sla_breached) AS sla_breach_count
    FROM site_downtime_logs
    GROUP BY site_code
) dt ON dt.site_code = s.site_code
LEFT JOIN (
    SELECT
        site_code,
        COUNT(*) AS open_ticket_count
    FROM incident_tickets
    WHERE status IN ('Open', 'In Progress', 'Escalated')
    GROUP BY site_code
) tk ON tk.site_code = s.site_code
GROUP BY
    s.site_code, s.region, s.city, s.site_type, s.tier, s.vendor, s.target_sla_pct, s.status,
    dt.total_downtime_minutes, dt.sla_breach_count, tk.open_ticket_count;

-- -----------------------------------------------------------------------------
-- 9. SUPABASE SECURITY: Disable RLS on dummy tables + Grant SELECT to read_only_user
-- -----------------------------------------------------------------------------
ALTER TABLE sites_inventory DISABLE ROW LEVEL SECURITY;
ALTER TABLE odp_availability DISABLE ROW LEVEL SECURITY;
ALTER TABLE network_traffic DISABLE ROW LEVEL SECURITY;
ALTER TABLE site_downtime_logs DISABLE ROW LEVEL SECURITY;
ALTER TABLE incident_tickets DISABLE ROW LEVEL SECURITY;
ALTER TABLE sla_monthly_summary DISABLE ROW LEVEL SECURITY;

GRANT SELECT ON
    sites_inventory,
    odp_availability,
    network_traffic,
    site_downtime_logs,
    incident_tickets,
    sla_monthly_summary,
    vw_site_health_overview
TO read_only_user;
