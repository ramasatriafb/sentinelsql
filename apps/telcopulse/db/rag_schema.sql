-- =============================================================================
-- TelcoPulse AI — Hybrid RAG Schema (PostgreSQL pgvector + tsvector RRF)
-- Zero-budget single-database replacement for separate vector databases.
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS sop_documents (
    id SERIAL PRIMARY KEY,
    document_name TEXT NOT NULL,
    section TEXT NOT NULL,
    content TEXT NOT NULL,
    content_hash TEXT NOT NULL UNIQUE,
    -- Optional dense embedding (768-d, e.g., Gemini text-embedding-004). NULL allowed for FTS-only tests.
    embedding vector(768),
    search_vector tsvector GENERATED ALWAYS AS (
        to_tsvector('english', coalesce(document_name, '') || ' ' || coalesce(section, '') || ' ' || coalesce(content, ''))
    ) STORED,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Indexes: HNSW for fast cosine vector similarity + GIN for exact lexical/error-code search
CREATE INDEX IF NOT EXISTS idx_sop_embedding_hnsw
    ON sop_documents USING hnsw (embedding vector_cosine_ops);

CREATE INDEX IF NOT EXISTS idx_sop_search_vector_gin
    ON sop_documents USING gin (search_vector);

-- Seed 5 fictional telecom troubleshooting SOP runbook chunks (idempotent via content_hash)
INSERT INTO sop_documents (document_name, section, content, content_hash)
VALUES
    (
        'SOP-NET-001_Backhaul_Fiber.pdf',
        'Fiber Cut Recovery',
        'Error Code ERR-OPT-401 (LOS - Loss of Signal): Verify OTDR trace to pinpoint break distance. Reroute traffic via backup ring protection path before dispatching splicing crew. Target MTTR for Gold tier sites is under 90 minutes.',
        md5('SOP-NET-001_Backhaul_Fiber.pdf::Fiber Cut Recovery::ERR-OPT-401')
    ),
    (
        'SOP-NET-002_Power_Rectifier.pdf',
        'Power Outage & Rectifier Failure',
        'Error Code ERR-PWR-204 (DC Low Voltage): Check utility PLN mains status and ATS transfer switch. Verify battery bank voltage (>48V DC) and dispatch portable genset if outage exceeds 45 minutes on Gold/Silver tier sites.',
        md5('SOP-NET-002_Power_Rectifier.pdf::Power Outage::ERR-PWR-204')
    ),
    (
        'SOP-NET-003_RRU_Hardware.pdf',
        'RRU Hardware Fault Escalation',
        'Error Code ERR-RRU-502 (CPRI Link Down): Perform remote soft reset first. If alarm persists after 10 minutes, check SFP optical transceiver temperature and open Vendor Escalation ticket (Ericsson/Nokia/Huawei/ZTE) with hardware serial number.',
        md5('SOP-NET-003_RRU_Hardware.pdf::RRU Fault::ERR-RRU-502')
    ),
    (
        'SOP-NET-004_Latency_PRB.pdf',
        'High Latency & PRB Congestion',
        'When avg_latency_ms exceeds 45 ms or prb_utilization_pct exceeds 80 percent during peak hours, enable load-balancing parameters across neighboring sectors, inspect backhaul throughput saturation, and schedule capacity upgrade review.',
        md5('SOP-NET-004_Latency_PRB.pdf::Latency PRB::HIGH_PRB')
    ),
    (
        'SOP-NET-005_ODP_Capacity.pdf',
        'ODP Port Degradation & Expansion',
        'When ODP port utilization reaches >= 85 percent (used_ports / total_ports), freeze non-urgent activations on the cluster, audit inactive drop cables, and submit splitter expansion work order (16 -> 32 or 32 -> 64 ports).',
        md5('SOP-NET-005_ODP_Capacity.pdf::ODP Capacity::PORT_UTIL_85')
    )
ON CONFLICT (content_hash) DO NOTHING;

-- Supabase read_only_user access
ALTER TABLE sop_documents DISABLE ROW LEVEL SECURITY;
GRANT SELECT ON sop_documents TO read_only_user;
