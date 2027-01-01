"""Pytest security suite for SentinelSQL core read-only SQL AST guardrails (sqlglot)."""

import pytest

from core.guardrails import SQLGuardrailError, validate_and_sanitize_sql


def test_allows_valid_select_and_injects_limit():
    sql = "SELECT city, avg_latency_ms FROM network_traffic ORDER BY avg_latency_ms DESC"
    result = validate_and_sanitize_sql(sql, max_rows=100)
    assert "LIMIT 100" in result


def test_preserves_existing_smaller_limit():
    sql = "SELECT city FROM network_traffic LIMIT 5;"
    result = validate_and_sanitize_sql(sql, max_rows=100)
    assert result.endswith("LIMIT 5")


def test_caps_oversized_limit():
    sql = "SELECT * FROM site_downtime_logs LIMIT 5000"
    result = validate_and_sanitize_sql(sql, max_rows=100)
    assert result.endswith("LIMIT 100")


def test_caps_limit_all():
    sql = "SELECT * FROM site_downtime_logs LIMIT ALL"
    result = validate_and_sanitize_sql(sql, max_rows=100)
    assert result.endswith("LIMIT 100")


def test_allows_valid_with_cte():
    sql = (
        "WITH top_cities AS ("
        "SELECT city, AVG(availability_pct) AS avg_avail FROM odp_availability GROUP BY city"
        ") SELECT * FROM top_cities ORDER BY avg_avail ASC"
    )
    result = validate_and_sanitize_sql(sql, max_rows=100)
    assert result.endswith("LIMIT 100")


def test_allows_multitable_join_with_filter():
    sql = (
        "SELECT s.vendor, SUM(d.downtime_minutes) AS total_dt, "
        "COUNT(*) FILTER (WHERE d.sla_breached) AS breaches "
        "FROM site_downtime_logs d JOIN sites_inventory s ON s.site_code = d.site_code "
        "GROUP BY s.vendor ORDER BY total_dt DESC"
    )
    result = validate_and_sanitize_sql(sql, max_rows=100)
    assert "LIMIT 100" in result


def test_allows_double_dash_inside_string_literal():
    sql = "SELECT * FROM incident_tickets WHERE resolution_notes = 'link ok -- verified'"
    result = validate_and_sanitize_sql(sql, max_rows=100)
    assert "'link ok -- verified'" in result
    assert "LIMIT 100" in result


@pytest.mark.parametrize(
    "bad_sql",
    [
        "DROP TABLE site_downtime_logs;",
        "DELETE FROM network_traffic WHERE city = 'Jakarta'",
        "UPDATE odp_availability SET availability_pct = 100",
        "INSERT INTO network_traffic (city, avg_latency_ms, packet_loss_pct, recorded_date) VALUES ('X', 1, 0, '2026-01-01')",
        "TRUNCATE TABLE site_downtime_logs",
        "ALTER TABLE odp_availability ADD COLUMN hacked TEXT",
        "WITH evil AS (DELETE FROM site_downtime_logs RETURNING *) SELECT * FROM evil",
        "SELECT * FROM network_traffic; DROP TABLE site_downtime_logs;",
        "SELECT * FROM network_traffic -- ignore limit",
        "SELECT /* comment */ * FROM network_traffic",
        "SELECT table_name FROM information_schema.tables",
        "SELECT * FROM pg_catalog.pg_tables",
        "SELECT * FROM pg_roles",
        "",
        "   ",
    ],
)
def test_blocks_unsafe_queries(bad_sql: str):
    with pytest.raises(SQLGuardrailError):
        validate_and_sanitize_sql(bad_sql, max_rows=100)
