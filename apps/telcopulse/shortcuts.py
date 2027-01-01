"""Zero-token pre-built SQL shortcut commands for TelcoPulse AI Telegram Bot."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ShortcutCommand:
    """Trusted read-only shortcut query executed with zero LLM tokens."""

    command: str
    title: str
    sql: str


SHORTCUTS: dict[str, ShortcutCommand] = {
    "/vendors": ShortcutCommand(
        command="/vendors",
        title="Vendor Downtime & SLA Breaches",
        sql=(
            "SELECT s.vendor, "
            "SUM(d.downtime_minutes) AS total_downtime_minutes, "
            "COUNT(*) FILTER (WHERE d.sla_breached) AS sla_breaches "
            "FROM site_downtime_logs d "
            "JOIN sites_inventory s ON s.site_code = d.site_code "
            "GROUP BY s.vendor "
            "ORDER BY total_downtime_minutes DESC "
            "LIMIT 10"
        ),
    ),
    "/sla": ShortcutCommand(
        command="/sla",
        title="Regional SLA Misses & Estimated Penalty (USD)",
        sql=(
            "SELECT region, "
            "COUNT(*) FILTER (WHERE NOT sla_met) AS months_missed, "
            "SUM(penalty_usd_est) AS total_penalty_usd "
            "FROM sla_monthly_summary "
            "GROUP BY region "
            "ORDER BY total_penalty_usd DESC "
            "LIMIT 10"
        ),
    ),
    "/tickets": ShortcutCommand(
        command="/tickets",
        title="Critical Open / Escalated NOC Tickets",
        sql=(
            "SELECT t.ticket_id, t.site_code, s.city, s.vendor, t.category, t.status "
            "FROM incident_tickets t "
            "JOIN sites_inventory s ON s.site_code = t.site_code "
            "WHERE t.severity = 'Critical' AND t.status IN ('Open', 'Escalated') "
            "ORDER BY t.created_at DESC "
            "LIMIT 10"
        ),
    ),
    "/odp": ShortcutCommand(
        command="/odp",
        title="Top 5 Sites by ODP Port Utilization (%)",
        sql=(
            "SELECT site_code, city, "
            "ROUND(AVG(used_ports::numeric / total_ports * 100), 2) AS avg_port_utilization_pct "
            "FROM odp_availability "
            "GROUP BY site_code, city "
            "ORDER BY avg_port_utilization_pct DESC "
            "LIMIT 5"
        ),
    ),
}
