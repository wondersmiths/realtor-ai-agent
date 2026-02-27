"""Follow-Up Tool - Generate, send, and track follow-up messages across channels."""

import json
import fcntl
from datetime import datetime, timezone
from typing import Any
from pathlib import Path

from realtor.tools.base_shim import Tool

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "store"
FOLLOW_UPS_FILE = DATA_DIR / "follow_ups.json"
LEADS_FILE = DATA_DIR / "leads.json"


def _load_json(filepath: Path) -> list[dict]:
    if not filepath.exists():
        return []
    with open(filepath, "r") as f:
        return json.load(f)


def _save_json(filepath: Path, data: list[dict]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp = filepath.with_suffix(".tmp")
    with open(tmp, "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        json.dump(data, f, indent=2, default=str)
        fcntl.flock(f, fcntl.LOCK_UN)
    tmp.replace(filepath)


# Message templates for different follow-up types
TEMPLATES = {
    "initial_contact": (
        "Hi {lead_name}, I'm {agent_name} with our real estate team. "
        "I noticed you're interested in {property_type} properties in the "
        "{locations} area. I'd love to help you find the perfect home. "
        "When would be a good time to chat about what you're looking for?"
    ),
    "property_match": (
        "Hi {lead_name}! Great news - I found some properties that match "
        "your criteria in {locations}. I think you'll really like what's "
        "available in your ${budget_min:,}-${budget_max:,} range. "
        "Would you like to schedule viewings this week?"
    ),
    "showing_reminder_24h": (
        "Hi {lead_name}, this is a reminder about your property showing tomorrow "
        "at {showing_time} at {property_address}. Your agent {agent_name} will "
        "meet you there. Please let us know if you need to reschedule."
    ),
    "showing_reminder_2h": (
        "Hi {lead_name}! Just a quick reminder - your showing at "
        "{property_address} is in 2 hours at {showing_time}. See you there!"
    ),
    "post_showing": (
        "Hi {lead_name}, thanks for viewing {property_address} today! "
        "I'd love to hear your thoughts. What did you think of the property? "
        "Is there anything else you'd like to see?"
    ),
    "re_engagement": (
        "Hi {lead_name}, hope you're doing well! I wanted to share some exciting "
        "new listings in the {locations} area that just came on the market. "
        "The market is moving fast - would you like me to send over the details?"
    ),
}


class FollowUpTool(Tool):
    @property
    def name(self) -> str:
        return "follow_up"

    @property
    def description(self) -> str:
        return (
            "Generate and send follow-up messages to leads across channels. "
            "Actions: generate (create message from template), send (record a sent message), "
            "list (view follow-up history), track (update delivery/response status). "
            "Templates: initial_contact, property_match, showing_reminder_24h, "
            "showing_reminder_2h, post_showing, re_engagement."
        )

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["generate", "send", "list", "track"],
                    "description": "The operation to perform.",
                },
                "lead_id": {
                    "type": "string",
                    "description": "Lead ID for the follow-up.",
                },
                "agent_id": {
                    "type": "string",
                    "description": "Agent ID sending the message.",
                },
                "channel": {
                    "type": "string",
                    "enum": ["email", "sms", "whatsapp", "web"],
                    "description": "Channel to send through.",
                },
                "template": {
                    "type": "string",
                    "enum": [
                        "initial_contact", "property_match",
                        "showing_reminder_24h", "showing_reminder_2h",
                        "post_showing", "re_engagement",
                    ],
                    "description": "Message template to use.",
                },
                "message_content": {
                    "type": "string",
                    "description": "Custom message content (overrides template).",
                },
                "follow_up_id": {
                    "type": "string",
                    "description": "Follow-up ID for track action.",
                },
                "status": {
                    "type": "string",
                    "enum": ["sent", "delivered", "failed", "response_received"],
                    "description": "New status for track action.",
                },
                "context": {
                    "type": "object",
                    "description": "Additional context for template rendering (e.g. showing_time, property_address).",
                },
            },
            "required": ["action"],
        }

    async def execute(self, **kwargs: Any) -> str:
        action = kwargs.get("action")

        if action == "generate":
            return self._generate(kwargs)
        elif action == "send":
            return self._send(kwargs)
        elif action == "list":
            return self._list_follow_ups(kwargs)
        elif action == "track":
            return self._track(kwargs)
        else:
            return f"Error: Unknown action '{action}'"

    def _generate(self, kwargs: dict) -> str:
        lead_id = kwargs.get("lead_id")
        template_name = kwargs.get("template")
        context = kwargs.get("context", {})

        if not lead_id or not template_name:
            return "Error: lead_id and template are required for generate."

        if template_name not in TEMPLATES:
            return f"Error: Unknown template '{template_name}'. Available: {', '.join(TEMPLATES.keys())}"

        leads = _load_json(LEADS_FILE)
        lead = next((l for l in leads if l["id"] == lead_id), None)
        if not lead:
            return f"Error: Lead '{lead_id}' not found."

        # Load agent info if available
        agent_name = "your agent"
        agent_id = kwargs.get("agent_id") or lead.get("assigned_agent_id")
        if agent_id:
            agents = _load_json(DATA_DIR / "agents.json")
            agent = next((a for a in agents if a["id"] == agent_id), None)
            if agent:
                agent_name = agent["name"]

        locations = ", ".join(lead.get("preferred_locations", [])[:3]) or "your area"

        template_vars = {
            "lead_name": lead.get("name", "there").split()[0],
            "agent_name": agent_name,
            "property_type": (lead.get("property_type") or "").replace("_", " "),
            "locations": locations,
            "budget_min": lead.get("budget_min", 0),
            "budget_max": lead.get("budget_max", 0),
            **context,
        }

        try:
            message = TEMPLATES[template_name].format(**template_vars)
        except KeyError as e:
            return f"Error: Missing template variable {e}. Provide it in 'context'."

        channel = kwargs.get("channel") or lead.get("channel_preference", "email")

        return (
            f"Generated {template_name} message for {lead['name']} via {channel}:\n\n"
            f"---\n{message}\n---\n\n"
            f"Use action 'send' to record and send this message."
        )

    def _send(self, kwargs: dict) -> str:
        lead_id = kwargs.get("lead_id")
        agent_id = kwargs.get("agent_id")
        channel = kwargs.get("channel")
        message = kwargs.get("message_content")
        template = kwargs.get("template", "custom")

        if not lead_id or not message:
            return "Error: lead_id and message_content are required for send."

        if not channel:
            leads = _load_json(LEADS_FILE)
            lead = next((l for l in leads if l["id"] == lead_id), None)
            channel = (lead or {}).get("channel_preference", "email")

        follow_ups = _load_json(FOLLOW_UPS_FILE)
        max_num = 0
        for f in follow_ups:
            try:
                num = int(f["id"].split("_")[1])
                max_num = max(max_num, num)
            except (IndexError, ValueError):
                pass
        new_id = f"fu_{max_num + 1:03d}"
        now = datetime.now(timezone.utc).isoformat()

        fu = {
            "id": new_id,
            "lead_id": lead_id,
            "agent_id": agent_id or "system",
            "channel": channel,
            "message_content": message,
            "sent_at": now,
            "status": "sent",
            "response_received": False,
            "follow_up_type": template,
            "template_used": template,
        }
        follow_ups.append(fu)
        _save_json(FOLLOW_UPS_FILE, follow_ups)

        # Update lead's follow-up tracking
        leads = _load_json(LEADS_FILE)
        for i, l in enumerate(leads):
            if l["id"] == lead_id:
                leads[i]["last_contacted"] = now
                leads[i]["follow_up_count"] = (l.get("follow_up_count") or 0) + 1
                leads[i]["updated_at"] = now
                break
        _save_json(LEADS_FILE, leads)

        return (
            f"Follow-up sent!\n"
            f"ID: {new_id}\n"
            f"To: {lead_id} via {channel}\n"
            f"Type: {template}\n"
            f"Status: sent\n\n"
            f"Note: In production, this would be routed through the {channel} channel adapter."
        )

    def _list_follow_ups(self, kwargs: dict) -> str:
        follow_ups = _load_json(FOLLOW_UPS_FILE)
        lead_id = kwargs.get("lead_id")
        agent_id = kwargs.get("agent_id")

        if lead_id:
            follow_ups = [f for f in follow_ups if f.get("lead_id") == lead_id]
        if agent_id:
            follow_ups = [f for f in follow_ups if f.get("agent_id") == agent_id]

        if not follow_ups:
            return "No follow-ups found."

        follow_ups.sort(key=lambda f: f.get("sent_at", ""), reverse=True)
        summary = []
        for f in follow_ups:
            resp = " [responded]" if f.get("response_received") else ""
            summary.append(
                f"- {f['id']}: {f.get('sent_at', 'unknown')[:16]} | "
                f"Lead: {f.get('lead_id')} | Channel: {f.get('channel')} | "
                f"Type: {f.get('follow_up_type')} | Status: {f.get('status')}{resp}"
            )
        return f"Found {len(follow_ups)} follow-ups:\n" + "\n".join(summary)

    def _track(self, kwargs: dict) -> str:
        fu_id = kwargs.get("follow_up_id")
        new_status = kwargs.get("status")

        if not fu_id or not new_status:
            return "Error: follow_up_id and status are required for track."

        follow_ups = _load_json(FOLLOW_UPS_FILE)
        idx = next((i for i, f in enumerate(follow_ups) if f["id"] == fu_id), None)
        if idx is None:
            return f"Error: Follow-up '{fu_id}' not found."

        follow_ups[idx]["status"] = new_status
        if new_status == "response_received":
            follow_ups[idx]["response_received"] = True
        _save_json(FOLLOW_UPS_FILE, follow_ups)

        return f"Follow-up '{fu_id}' updated to status: {new_status}"
