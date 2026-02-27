"""Agent Store Tool - CRUD operations for agent profiles with availability lookup."""

import json
import fcntl
from datetime import datetime, timezone
from typing import Any
from pathlib import Path

from realtor.tools.base_shim import Tool

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "store"
AGENTS_FILE = DATA_DIR / "agents.json"


def _load_agents() -> list[dict]:
    if not AGENTS_FILE.exists():
        return []
    with open(AGENTS_FILE, "r") as f:
        return json.load(f)


def _save_agents(agents: list[dict]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp = AGENTS_FILE.with_suffix(".tmp")
    with open(tmp, "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        json.dump(agents, f, indent=2, default=str)
        fcntl.flock(f, fcntl.LOCK_UN)
    tmp.replace(AGENTS_FILE)


class AgentStoreTool(Tool):
    @property
    def name(self) -> str:
        return "agent_store"

    @property
    def description(self) -> str:
        return (
            "Manage real estate agent profiles. Actions: list (all agents), get (by id), "
            "create (new agent), update (modify agent), delete (remove agent), "
            "find_available (find agents available at a specific date/time)."
        )

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["list", "get", "create", "update", "delete", "find_available"],
                    "description": "The operation to perform.",
                },
                "id": {
                    "type": "string",
                    "description": "Agent ID (required for get, update, delete).",
                },
                "data": {
                    "type": "object",
                    "description": "Agent data for create/update. Fields: name, email, phone, license_number, specializations, service_areas, availability.",
                },
                "datetime": {
                    "type": "string",
                    "description": "ISO datetime string for find_available action (e.g. '2026-03-01T14:00:00').",
                },
                "duration_minutes": {
                    "type": "integer",
                    "description": "Duration in minutes for availability check (default 30).",
                },
            },
            "required": ["action"],
        }

    async def execute(self, **kwargs: Any) -> str:
        action = kwargs.get("action")
        agent_id = kwargs.get("id")
        data = kwargs.get("data", {})
        dt_str = kwargs.get("datetime")
        duration = kwargs.get("duration_minutes", 30)

        if action == "list":
            return self._list_agents()
        elif action == "get":
            return self._get_agent(agent_id)
        elif action == "create":
            return self._create_agent(data)
        elif action == "update":
            return self._update_agent(agent_id, data)
        elif action == "delete":
            return self._delete_agent(agent_id)
        elif action == "find_available":
            return self._find_available(dt_str, duration)
        else:
            return f"Error: Unknown action '{action}'"

    def _list_agents(self) -> str:
        agents = _load_agents()
        if not agents:
            return "No agents found."
        summary = []
        for a in agents:
            summary.append(
                f"- {a['id']}: {a['name']} | {a.get('email', '')} | "
                f"Specializations: {', '.join(a.get('specializations', []))} | "
                f"Areas: {', '.join(a.get('service_areas', []))} | "
                f"Closing rate: {a.get('closing_rate', 0):.0%}"
            )
        return f"Found {len(agents)} agents:\n" + "\n".join(summary)

    def _get_agent(self, agent_id: str) -> str:
        if not agent_id:
            return "Error: 'id' is required for get action."
        agents = _load_agents()
        agent = next((a for a in agents if a["id"] == agent_id), None)
        if not agent:
            return f"Error: Agent '{agent_id}' not found."
        return json.dumps(agent, indent=2, default=str)

    def _create_agent(self, data: dict) -> str:
        if not data or not data.get("name"):
            return "Error: 'data' with at least 'name' is required for create."
        agents = _load_agents()
        max_num = 0
        for a in agents:
            try:
                num = int(a["id"].split("_")[1])
                max_num = max(max_num, num)
            except (IndexError, ValueError):
                pass
        new_id = f"agent_{max_num + 1:03d}"
        agent = {
            "id": new_id,
            "name": data["name"],
            "email": data.get("email", ""),
            "phone": data.get("phone", ""),
            "license_number": data.get("license_number", ""),
            "specializations": data.get("specializations", []),
            "service_areas": data.get("service_areas", []),
            "active_listings": 0,
            "leads_assigned": 0,
            "closing_rate": 0.0,
            "availability": data.get("availability", {
                "monday": [{"start": "09:00", "end": "17:00"}],
                "tuesday": [{"start": "09:00", "end": "17:00"}],
                "wednesday": [{"start": "09:00", "end": "17:00"}],
                "thursday": [{"start": "09:00", "end": "17:00"}],
                "friday": [{"start": "09:00", "end": "17:00"}],
                "saturday": [],
                "sunday": [],
            }),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        agents.append(agent)
        _save_agents(agents)
        return f"Agent created successfully:\n{json.dumps(agent, indent=2, default=str)}"

    def _update_agent(self, agent_id: str, data: dict) -> str:
        if not agent_id:
            return "Error: 'id' is required for update."
        if not data:
            return "Error: 'data' is required for update."
        agents = _load_agents()
        idx = next((i for i, a in enumerate(agents) if a["id"] == agent_id), None)
        if idx is None:
            return f"Error: Agent '{agent_id}' not found."
        for key, val in data.items():
            if key != "id":
                agents[idx][key] = val
        _save_agents(agents)
        return f"Agent '{agent_id}' updated:\n{json.dumps(agents[idx], indent=2, default=str)}"

    def _delete_agent(self, agent_id: str) -> str:
        if not agent_id:
            return "Error: 'id' is required for delete."
        agents = _load_agents()
        original_len = len(agents)
        agents = [a for a in agents if a["id"] != agent_id]
        if len(agents) == original_len:
            return f"Error: Agent '{agent_id}' not found."
        _save_agents(agents)
        return f"Agent '{agent_id}' deleted successfully."

    def _find_available(self, dt_str: str, duration: int) -> str:
        if not dt_str:
            return "Error: 'datetime' is required for find_available."
        try:
            dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        except ValueError:
            return f"Error: Invalid datetime format '{dt_str}'. Use ISO format (e.g. '2026-03-01T14:00:00')."

        day_name = dt.strftime("%A").lower()
        request_start = dt.strftime("%H:%M")
        end_hour = dt.hour + (dt.minute + duration) // 60
        end_minute = (dt.minute + duration) % 60
        request_end = f"{end_hour:02d}:{end_minute:02d}"

        agents = _load_agents()
        # Also check existing showings for conflicts
        showings_file = DATA_DIR / "showings.json"
        showings = []
        if showings_file.exists():
            with open(showings_file, "r") as f:
                showings = json.load(f)

        available = []
        for agent in agents:
            avail = agent.get("availability", {}).get(day_name, [])
            is_available = False
            for slot in avail:
                if slot["start"] <= request_start and request_end <= slot["end"]:
                    is_available = True
                    break
            if not is_available:
                continue

            # Check for conflicting showings
            has_conflict = False
            buffer_minutes = 15
            for s in showings:
                if s.get("agent_id") != agent["id"] or s.get("status") == "cancelled":
                    continue
                try:
                    s_dt = datetime.fromisoformat(s["scheduled_at"].replace("Z", "+00:00"))
                    s_end = s_dt.timestamp() + (s.get("duration_minutes", 30) + buffer_minutes) * 60
                    req_end_ts = dt.timestamp() + duration * 60
                    if not (dt.timestamp() >= s_end or req_end_ts <= s_dt.timestamp() - buffer_minutes * 60):
                        has_conflict = True
                        break
                except (ValueError, KeyError):
                    continue

            if not has_conflict:
                available.append(
                    f"- {agent['id']}: {agent['name']} | "
                    f"Areas: {', '.join(agent.get('service_areas', []))} | "
                    f"Closing rate: {agent.get('closing_rate', 0):.0%}"
                )

        if not available:
            return f"No agents available at {dt_str} for {duration} minutes."
        return f"Available agents at {dt_str} ({duration} min):\n" + "\n".join(available)
