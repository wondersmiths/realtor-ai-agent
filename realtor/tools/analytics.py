"""Analytics Tool - Generate daily/on-demand reports for the real estate team."""

from __future__ import annotations

import json
from datetime import datetime, timezone, timedelta
from typing import Any
from pathlib import Path
from collections import Counter

from realtor.tools.base_shim import Tool

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "store"


def _load_json(filename: str) -> list[dict]:
    filepath = DATA_DIR / filename
    if not filepath.exists():
        return []
    with open(filepath, "r") as f:
        return json.load(f)


def _parse_dt(dt_str: str) -> datetime | None:
    if not dt_str:
        return None
    try:
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except (ValueError, TypeError):
        return None


class AnalyticsTool(Tool):
    @property
    def name(self) -> str:
        return "analytics"

    @property
    def description(self) -> str:
        return (
            "Generate analytics reports for the real estate team. "
            "Actions: daily_summary (full daily report), lead_pipeline (lead funnel), "
            "agent_performance (per-agent metrics), showing_report (showing stats), "
            "channel_effectiveness (follow-up channel comparison)."
        )

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "daily_summary", "lead_pipeline", "agent_performance",
                        "showing_report", "channel_effectiveness",
                    ],
                    "description": "Type of report to generate.",
                },
                "date_from": {
                    "type": "string",
                    "description": "Start date for report range (ISO format, default: 7 days ago).",
                },
                "date_to": {
                    "type": "string",
                    "description": "End date for report range (ISO format, default: today).",
                },
            },
            "required": ["action"],
        }

    async def execute(self, **kwargs: Any) -> str:
        action = kwargs.get("action")
        now = datetime.now(timezone.utc)
        date_from = _parse_dt(kwargs.get("date_from", "")) or (now - timedelta(days=7))
        date_to = _parse_dt(kwargs.get("date_to", "")) or now

        leads = _load_json("leads.json")
        properties = _load_json("properties.json")
        agents = _load_json("agents.json")
        showings = _load_json("showings.json")
        follow_ups = _load_json("follow_ups.json")

        if action == "daily_summary":
            return self._daily_summary(leads, properties, agents, showings, follow_ups, date_from, date_to)
        elif action == "lead_pipeline":
            return self._lead_pipeline(leads)
        elif action == "agent_performance":
            return self._agent_performance(agents, leads, showings, follow_ups)
        elif action == "showing_report":
            return self._showing_report(showings, date_from, date_to)
        elif action == "channel_effectiveness":
            return self._channel_effectiveness(follow_ups, date_from, date_to)
        else:
            return f"Error: Unknown action '{action}'"

    def _daily_summary(self, leads, properties, agents, showings, follow_ups, date_from, date_to) -> str:
        today = datetime.now(timezone.utc).date()

        # Count leads created in period
        new_leads_period = sum(
            1 for l in leads
            if _parse_dt(l.get("created_at")) and _parse_dt(l["created_at"]).date() >= date_from.date()
        )
        new_leads_today = sum(
            1 for l in leads
            if _parse_dt(l.get("created_at")) and _parse_dt(l["created_at"]).date() == today
        )
        active_leads = sum(1 for l in leads if l.get("status") == "active")

        # Showings
        showings_scheduled = sum(
            1 for s in showings
            if s.get("status") == "scheduled"
            and _parse_dt(s.get("scheduled_at"))
            and _parse_dt(s["scheduled_at"]).date() >= date_from.date()
        )
        showings_completed = sum(
            1 for s in showings if s.get("status") == "completed"
            and _parse_dt(s.get("scheduled_at"))
            and _parse_dt(s["scheduled_at"]).date() >= date_from.date()
        )
        showings_today = [
            s for s in showings
            if _parse_dt(s.get("scheduled_at"))
            and _parse_dt(s["scheduled_at"]).date() == today
            and s.get("status") != "cancelled"
        ]

        # Follow-ups
        fus_period = [
            f for f in follow_ups
            if _parse_dt(f.get("sent_at"))
            and _parse_dt(f["sent_at"]).date() >= date_from.date()
        ]
        fus_with_response = sum(1 for f in fus_period if f.get("response_received"))
        response_rate = (fus_with_response / len(fus_period) * 100) if fus_period else 0

        # Pipeline value
        pipeline_value = sum(l.get("budget_max", 0) or 0 for l in leads if l.get("status") == "active")

        # Alerts
        alerts = []
        for l in leads:
            if l.get("status") != "active":
                continue
            last = _parse_dt(l.get("last_contacted"))
            if last and (datetime.now(timezone.utc) - last).days > 3:
                alerts.append(f"Overdue follow-up: {l['name']} ({l['id']}) - last contact {last.date()}")
            if (l.get("intent_score") or 0) >= 75:
                has_upcoming = any(
                    s for s in showings
                    if s.get("lead_id") == l["id"] and s.get("status") == "scheduled"
                )
                if not has_upcoming:
                    alerts.append(f"High-intent lead without showing: {l['name']} ({l['id']})")

        report = f"""## Daily Pipeline Report - {today.strftime('%B %d, %Y')}

### Key Metrics
| Metric | Today | This Week |
|--------|-------|-----------|
| New Leads | {new_leads_today} | {new_leads_period} |
| Active Leads | {active_leads} | - |
| Showings Scheduled | {len(showings_today)} | {showings_scheduled} |
| Showings Completed | - | {showings_completed} |
| Follow-ups Sent | - | {len(fus_period)} |
| Response Rate | - | {response_rate:.0f}% |

### Pipeline Value: ${pipeline_value:,}
"""
        # Today's showings
        if showings_today:
            report += "\n### Today's Showings\n"
            agents_map = {a["id"]: a["name"] for a in agents}
            for s in sorted(showings_today, key=lambda x: x.get("scheduled_at", "")):
                dt = _parse_dt(s["scheduled_at"])
                time_str = dt.strftime("%I:%M %p") if dt else "TBD"
                report += (
                    f"- {time_str} - {agents_map.get(s.get('agent_id'), 'TBD')} "
                    f"showing {s.get('property_id')} to {s.get('lead_id')}\n"
                )

        # Alerts
        if alerts:
            report += "\n### Alerts\n"
            for a in alerts[:10]:
                report += f"- {a}\n"

        return report

    def _lead_pipeline(self, leads) -> str:
        status_counts = Counter(l.get("status", "unknown") for l in leads)
        status_values = {}
        for l in leads:
            s = l.get("status", "unknown")
            status_values[s] = status_values.get(s, 0) + (l.get("budget_max", 0) or 0)

        pipeline_order = ["new", "active", "under_contract", "closed", "cold", "lost"]
        report = "## Lead Pipeline\n\n| Stage | Count | Estimated Value |\n|-------|-------|----------------|\n"
        for stage in pipeline_order:
            count = status_counts.get(stage, 0)
            value = status_values.get(stage, 0)
            if count > 0:
                report += f"| {stage.replace('_', ' ').title()} | {count} | ${value:,} |\n"

        total = len(leads)
        report += f"\n**Total leads: {total}**"

        # Intent distribution
        intent_counts = Counter(l.get("intent_label") for l in leads if l.get("intent_label"))
        if intent_counts:
            report += "\n\n### Intent Distribution\n"
            for label in ["high", "medium", "low"]:
                count = intent_counts.get(label, 0)
                if count:
                    report += f"- **{label.title()}**: {count} leads\n"

        return report

    def _agent_performance(self, agents, leads, showings, follow_ups) -> str:
        report = "## Agent Performance\n\n"
        report += "| Agent | Leads | Active | Showings | Follow-ups | Response Rate | Closing Rate |\n"
        report += "|-------|-------|--------|----------|------------|---------------|-------------|\n"

        for agent in agents:
            aid = agent["id"]
            agent_leads = [l for l in leads if l.get("assigned_agent_id") == aid]
            active_leads = [l for l in agent_leads if l.get("status") == "active"]
            agent_showings = [s for s in showings if s.get("agent_id") == aid and s.get("status") != "cancelled"]
            agent_fus = [f for f in follow_ups if f.get("agent_id") == aid]
            responses = sum(1 for f in agent_fus if f.get("response_received"))
            resp_rate = (responses / len(agent_fus) * 100) if agent_fus else 0

            report += (
                f"| {agent['name']} | {len(agent_leads)} | {len(active_leads)} | "
                f"{len(agent_showings)} | {len(agent_fus)} | {resp_rate:.0f}% | "
                f"{agent.get('closing_rate', 0):.0%} |\n"
            )

        return report

    def _showing_report(self, showings, date_from, date_to) -> str:
        period_showings = [
            s for s in showings
            if _parse_dt(s.get("scheduled_at"))
            and date_from <= _parse_dt(s["scheduled_at"]) <= date_to
        ]

        status_counts = Counter(s.get("status", "unknown") for s in period_showings)
        report = f"## Showing Report ({date_from.date()} to {date_to.date()})\n\n"
        report += "| Status | Count |\n|--------|-------|\n"
        for status in ["scheduled", "completed", "cancelled", "rescheduled"]:
            count = status_counts.get(status, 0)
            if count:
                report += f"| {status.title()} | {count} |\n"
        report += f"\n**Total: {len(period_showings)}**\n"

        # Feedback summary
        with_feedback = [s for s in period_showings if s.get("feedback")]
        if with_feedback:
            report += "\n### Recent Feedback\n"
            for s in with_feedback[:5]:
                report += f"- {s['id']} ({s.get('property_id')}): {s['feedback']}\n"

        return report

    def _channel_effectiveness(self, follow_ups, date_from, date_to) -> str:
        period_fus = [
            f for f in follow_ups
            if _parse_dt(f.get("sent_at"))
            and date_from <= _parse_dt(f["sent_at"]) <= date_to
        ]

        channels = {}
        for f in period_fus:
            ch = f.get("channel", "unknown")
            if ch not in channels:
                channels[ch] = {"sent": 0, "delivered": 0, "responded": 0}
            channels[ch]["sent"] += 1
            if f.get("status") in ("delivered", "response_received"):
                channels[ch]["delivered"] += 1
            if f.get("response_received"):
                channels[ch]["responded"] += 1

        report = f"## Channel Effectiveness ({date_from.date()} to {date_to.date()})\n\n"
        report += "| Channel | Sent | Delivered | Responses | Response Rate |\n"
        report += "|---------|------|-----------|-----------|---------------|\n"
        for ch, stats in sorted(channels.items()):
            resp_rate = (stats["responded"] / stats["sent"] * 100) if stats["sent"] else 0
            report += (
                f"| {ch.title()} | {stats['sent']} | {stats['delivered']} | "
                f"{stats['responded']} | {resp_rate:.0f}% |\n"
            )

        if not channels:
            report += "\nNo follow-ups in this period.\n"

        return report
