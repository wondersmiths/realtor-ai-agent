"""Lead Store Tool - CRUD operations for lead records with search/filter."""

import json
import os
import fcntl
from datetime import datetime, timezone
from typing import Any
from pathlib import Path

from realtor.tools.base_shim import Tool

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "store"
LEADS_FILE = DATA_DIR / "leads.json"


def _load_leads() -> list[dict]:
    if not LEADS_FILE.exists():
        return []
    with open(LEADS_FILE, "r") as f:
        return json.load(f)


def _save_leads(leads: list[dict]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp = LEADS_FILE.with_suffix(".tmp")
    with open(tmp, "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        json.dump(leads, f, indent=2, default=str)
        fcntl.flock(f, fcntl.LOCK_UN)
    tmp.replace(LEADS_FILE)


class LeadStoreTool(Tool):
    @property
    def name(self) -> str:
        return "lead_store"

    @property
    def description(self) -> str:
        return (
            "Manage real estate leads. Actions: list (all leads), get (by id), "
            "create (new lead), update (modify lead), delete (remove lead), "
            "search (filter by status, intent_label, budget, location, tags, assigned_agent_id)."
        )

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["list", "get", "create", "update", "delete", "search"],
                    "description": "The operation to perform.",
                },
                "id": {
                    "type": "string",
                    "description": "Lead ID (required for get, update, delete).",
                },
                "data": {
                    "type": "object",
                    "description": "Lead data for create/update. Fields: name, email, phone, whatsapp, source, status, budget_min, budget_max, preferred_locations, property_type, bedrooms_min, assigned_agent_id, channel_preference, tags, notes.",
                },
                "filters": {
                    "type": "object",
                    "description": "Search filters. Fields: status, intent_label, budget_min, budget_max, location, tags, assigned_agent_id, source.",
                },
            },
            "required": ["action"],
        }

    async def execute(self, **kwargs: Any) -> str:
        action = kwargs.get("action")
        lead_id = kwargs.get("id")
        data = kwargs.get("data", {})
        filters = kwargs.get("filters", {})

        if action == "list":
            return self._list_leads()
        elif action == "get":
            return self._get_lead(lead_id)
        elif action == "create":
            return self._create_lead(data)
        elif action == "update":
            return self._update_lead(lead_id, data)
        elif action == "delete":
            return self._delete_lead(lead_id)
        elif action == "search":
            return self._search_leads(filters)
        else:
            return f"Error: Unknown action '{action}'"

    def _list_leads(self) -> str:
        leads = _load_leads()
        if not leads:
            return "No leads found."
        summary = []
        for l in leads:
            score_info = ""
            if l.get("intent_label"):
                score_info = f" | Intent: {l['intent_label']} ({l.get('intent_score', '?')})"
            summary.append(
                f"- {l['id']}: {l['name']} | {l.get('status', 'unknown')}{score_info} | "
                f"Budget: ${l.get('budget_min', 0):,}-${l.get('budget_max', 0):,} | "
                f"Agent: {l.get('assigned_agent_id', 'unassigned')}"
            )
        return f"Found {len(leads)} leads:\n" + "\n".join(summary)

    def _get_lead(self, lead_id: str) -> str:
        if not lead_id:
            return "Error: 'id' is required for get action."
        leads = _load_leads()
        lead = next((l for l in leads if l["id"] == lead_id), None)
        if not lead:
            return f"Error: Lead '{lead_id}' not found."
        return json.dumps(lead, indent=2, default=str)

    def _create_lead(self, data: dict) -> str:
        if not data or not data.get("name"):
            return "Error: 'data' with at least 'name' is required for create."
        leads = _load_leads()
        max_num = 0
        for l in leads:
            try:
                num = int(l["id"].split("_")[1])
                max_num = max(max_num, num)
            except (IndexError, ValueError):
                pass
        new_id = f"lead_{max_num + 1:03d}"
        now = datetime.now(timezone.utc).isoformat()
        lead = {
            "id": new_id,
            "name": data.get("name"),
            "email": data.get("email"),
            "phone": data.get("phone"),
            "whatsapp": data.get("whatsapp"),
            "source": data.get("source", "manual"),
            "status": data.get("status", "new"),
            "intent_score": None,
            "intent_label": None,
            "confidence": None,
            "budget_min": data.get("budget_min", 0),
            "budget_max": data.get("budget_max", 0),
            "preferred_locations": data.get("preferred_locations", []),
            "property_type": data.get("property_type"),
            "bedrooms_min": data.get("bedrooms_min"),
            "assigned_agent_id": data.get("assigned_agent_id"),
            "last_contacted": None,
            "next_follow_up": None,
            "follow_up_count": 0,
            "channel_preference": data.get("channel_preference", "email"),
            "tags": data.get("tags", []),
            "notes": data.get("notes", ""),
            "created_at": now,
            "updated_at": now,
        }
        leads.append(lead)
        _save_leads(leads)
        return f"Lead created successfully:\n{json.dumps(lead, indent=2, default=str)}"

    def _update_lead(self, lead_id: str, data: dict) -> str:
        if not lead_id:
            return "Error: 'id' is required for update."
        if not data:
            return "Error: 'data' is required for update."
        leads = _load_leads()
        idx = next((i for i, l in enumerate(leads) if l["id"] == lead_id), None)
        if idx is None:
            return f"Error: Lead '{lead_id}' not found."
        for key, val in data.items():
            if key != "id":
                leads[idx][key] = val
        leads[idx]["updated_at"] = datetime.now(timezone.utc).isoformat()
        _save_leads(leads)
        return f"Lead '{lead_id}' updated:\n{json.dumps(leads[idx], indent=2, default=str)}"

    def _delete_lead(self, lead_id: str) -> str:
        if not lead_id:
            return "Error: 'id' is required for delete."
        leads = _load_leads()
        original_len = len(leads)
        leads = [l for l in leads if l["id"] != lead_id]
        if len(leads) == original_len:
            return f"Error: Lead '{lead_id}' not found."
        _save_leads(leads)
        return f"Lead '{lead_id}' deleted successfully."

    def _search_leads(self, filters: dict) -> str:
        leads = _load_leads()
        results = leads

        if filters.get("status"):
            results = [l for l in results if l.get("status") == filters["status"]]
        if filters.get("intent_label"):
            results = [l for l in results if l.get("intent_label") == filters["intent_label"]]
        if filters.get("budget_min"):
            results = [l for l in results if (l.get("budget_max") or 0) >= filters["budget_min"]]
        if filters.get("budget_max"):
            results = [l for l in results if (l.get("budget_min") or 0) <= filters["budget_max"]]
        if filters.get("location"):
            loc = filters["location"].lower()
            results = [
                l for l in results
                if any(loc in p.lower() for p in (l.get("preferred_locations") or []))
            ]
        if filters.get("tags"):
            tag = filters["tags"].lower() if isinstance(filters["tags"], str) else filters["tags"]
            if isinstance(tag, str):
                results = [l for l in results if tag in [t.lower() for t in (l.get("tags") or [])]]
            else:
                results = [
                    l for l in results
                    if any(t.lower() in [lt.lower() for lt in (l.get("tags") or [])] for t in tag)
                ]
        if filters.get("assigned_agent_id"):
            results = [l for l in results if l.get("assigned_agent_id") == filters["assigned_agent_id"]]
        if filters.get("source"):
            results = [l for l in results if l.get("source") == filters["source"]]

        if not results:
            return "No leads match the given filters."
        summary = []
        for l in results:
            summary.append(
                f"- {l['id']}: {l['name']} | {l.get('status')} | "
                f"Budget: ${l.get('budget_min', 0):,}-${l.get('budget_max', 0):,}"
            )
        return f"Found {len(results)} matching leads:\n" + "\n".join(summary)
