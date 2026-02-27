"""Showing Scheduler Tool - Schedule, reschedule, cancel property showings with conflict detection."""

from __future__ import annotations

import json
import fcntl
from datetime import datetime, timezone, timedelta
from typing import Any
from pathlib import Path

from realtor.tools.base_shim import Tool

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "store"
SHOWINGS_FILE = DATA_DIR / "showings.json"
AGENTS_FILE = DATA_DIR / "agents.json"

BUFFER_MINUTES = 15
MIN_DURATION = 30
MAX_DURATION = 60
MIN_HOURS_AHEAD = 2


def _load_json(filepath: Path) -> list[dict]:
    if not filepath.exists():
        return []
    with open(filepath, "r") as f:
        return json.load(f)


def _save_showings(showings: list[dict]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp = SHOWINGS_FILE.with_suffix(".tmp")
    with open(tmp, "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        json.dump(showings, f, indent=2, default=str)
        fcntl.flock(f, fcntl.LOCK_UN)
    tmp.replace(SHOWINGS_FILE)


def _parse_dt(dt_str: str) -> datetime:
    dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


class ShowingSchedulerTool(Tool):
    @property
    def name(self) -> str:
        return "showing_scheduler"

    @property
    def description(self) -> str:
        return (
            "Schedule, reschedule, cancel, and list property showings. "
            "Includes conflict detection against agent availability and existing showings. "
            "Actions: schedule, reschedule, cancel, list, check_conflicts."
        )

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["schedule", "reschedule", "cancel", "list", "check_conflicts"],
                    "description": "The operation to perform.",
                },
                "showing_id": {
                    "type": "string",
                    "description": "Showing ID (required for reschedule, cancel).",
                },
                "lead_id": {
                    "type": "string",
                    "description": "Lead ID (required for schedule).",
                },
                "property_id": {
                    "type": "string",
                    "description": "Property ID (required for schedule).",
                },
                "agent_id": {
                    "type": "string",
                    "description": "Agent ID (required for schedule, check_conflicts).",
                },
                "scheduled_at": {
                    "type": "string",
                    "description": "ISO datetime for showing (e.g. '2026-03-01T14:00:00'). Required for schedule, reschedule.",
                },
                "duration_minutes": {
                    "type": "integer",
                    "description": "Showing duration in minutes (30-60, default 30).",
                },
                "notes": {
                    "type": "string",
                    "description": "Notes for the showing.",
                },
                "cancel_reason": {
                    "type": "string",
                    "description": "Reason for cancellation.",
                },
                "filters": {
                    "type": "object",
                    "description": "Filters for list action. Fields: agent_id, lead_id, property_id, status, date_from, date_to.",
                },
            },
            "required": ["action"],
        }

    async def execute(self, **kwargs: Any) -> str:
        action = kwargs.get("action")

        if action == "schedule":
            return self._schedule(kwargs)
        elif action == "reschedule":
            return self._reschedule(kwargs)
        elif action == "cancel":
            return self._cancel(kwargs)
        elif action == "list":
            return self._list_showings(kwargs.get("filters", {}))
        elif action == "check_conflicts":
            return self._check_conflicts(kwargs)
        else:
            return f"Error: Unknown action '{action}'"

    def _schedule(self, kwargs: dict) -> str:
        lead_id = kwargs.get("lead_id")
        property_id = kwargs.get("property_id")
        agent_id = kwargs.get("agent_id")
        dt_str = kwargs.get("scheduled_at")
        duration = kwargs.get("duration_minutes", 30)
        notes = kwargs.get("notes", "")

        if not all([lead_id, property_id, agent_id, dt_str]):
            return "Error: lead_id, property_id, agent_id, and scheduled_at are all required."

        if duration < MIN_DURATION or duration > MAX_DURATION:
            return f"Error: duration must be between {MIN_DURATION} and {MAX_DURATION} minutes."

        try:
            dt = _parse_dt(dt_str)
        except ValueError:
            return f"Error: Invalid datetime format '{dt_str}'."

        # Check minimum time ahead
        now = datetime.now(timezone.utc)
        if dt < now + timedelta(hours=MIN_HOURS_AHEAD):
            return f"Error: Showings must be scheduled at least {MIN_HOURS_AHEAD} hours ahead."

        # Check agent availability
        agents = _load_json(AGENTS_FILE)
        agent = next((a for a in agents if a["id"] == agent_id), None)
        if not agent:
            return f"Error: Agent '{agent_id}' not found."

        avail_check = self._check_agent_availability(agent, dt, duration)
        if avail_check:
            return avail_check

        # Check conflicts
        showings = _load_json(SHOWINGS_FILE)
        conflict = self._find_conflicts(showings, agent_id, property_id, lead_id, dt, duration)
        if conflict:
            return conflict

        # Create showing
        max_num = 0
        for s in showings:
            try:
                num = int(s["id"].split("_")[1])
                max_num = max(max_num, num)
            except (IndexError, ValueError):
                pass
        new_id = f"show_{max_num + 1:03d}"
        now_str = datetime.now(timezone.utc).isoformat()

        showing = {
            "id": new_id,
            "lead_id": lead_id,
            "property_id": property_id,
            "agent_id": agent_id,
            "scheduled_at": dt.isoformat(),
            "duration_minutes": duration,
            "status": "scheduled",
            "reminder_sent": False,
            "notes": notes,
            "feedback": None,
            "created_at": now_str,
        }
        showings.append(showing)
        _save_showings(showings)

        return (
            f"Showing scheduled successfully!\n"
            f"ID: {new_id}\n"
            f"Lead: {lead_id} | Property: {property_id} | Agent: {agent_id}\n"
            f"Date/Time: {dt.strftime('%B %d, %Y at %I:%M %p')}\n"
            f"Duration: {duration} minutes"
        )

    def _reschedule(self, kwargs: dict) -> str:
        showing_id = kwargs.get("showing_id")
        new_dt_str = kwargs.get("scheduled_at")

        if not showing_id or not new_dt_str:
            return "Error: showing_id and scheduled_at are required for reschedule."

        try:
            new_dt = _parse_dt(new_dt_str)
        except ValueError:
            return f"Error: Invalid datetime format '{new_dt_str}'."

        showings = _load_json(SHOWINGS_FILE)
        idx = next((i for i, s in enumerate(showings) if s["id"] == showing_id), None)
        if idx is None:
            return f"Error: Showing '{showing_id}' not found."

        showing = showings[idx]
        if showing["status"] == "cancelled":
            return "Error: Cannot reschedule a cancelled showing."

        # Check 4-hour rule before original time
        try:
            original_dt = _parse_dt(showing["scheduled_at"])
            if datetime.now(timezone.utc) > original_dt - timedelta(hours=4):
                return "Error: Must reschedule at least 4 hours before the original showing time."
        except ValueError:
            pass

        duration = showing.get("duration_minutes", 30)

        # Check agent availability
        agents = _load_json(AGENTS_FILE)
        agent = next((a for a in agents if a["id"] == showing["agent_id"]), None)
        if agent:
            avail_check = self._check_agent_availability(agent, new_dt, duration)
            if avail_check:
                return avail_check

        # Check conflicts (excluding current showing)
        other_showings = [s for s in showings if s["id"] != showing_id]
        conflict = self._find_conflicts(
            other_showings, showing["agent_id"], showing["property_id"],
            showing["lead_id"], new_dt, duration
        )
        if conflict:
            return conflict

        showings[idx]["scheduled_at"] = new_dt.isoformat()
        showings[idx]["status"] = "scheduled"
        showings[idx]["reminder_sent"] = False
        _save_showings(showings)

        return (
            f"Showing '{showing_id}' rescheduled to {new_dt.strftime('%B %d, %Y at %I:%M %p')}."
        )

    def _cancel(self, kwargs: dict) -> str:
        showing_id = kwargs.get("showing_id")
        reason = kwargs.get("cancel_reason", "No reason provided")

        if not showing_id:
            return "Error: showing_id is required for cancel."

        showings = _load_json(SHOWINGS_FILE)
        idx = next((i for i, s in enumerate(showings) if s["id"] == showing_id), None)
        if idx is None:
            return f"Error: Showing '{showing_id}' not found."

        showings[idx]["status"] = "cancelled"
        showings[idx]["notes"] = (showings[idx].get("notes") or "") + f"\nCancelled: {reason}"
        _save_showings(showings)

        return f"Showing '{showing_id}' cancelled. Reason: {reason}"

    def _list_showings(self, filters: dict) -> str:
        showings = _load_json(SHOWINGS_FILE)
        results = showings

        if filters.get("agent_id"):
            results = [s for s in results if s.get("agent_id") == filters["agent_id"]]
        if filters.get("lead_id"):
            results = [s for s in results if s.get("lead_id") == filters["lead_id"]]
        if filters.get("property_id"):
            results = [s for s in results if s.get("property_id") == filters["property_id"]]
        if filters.get("status"):
            results = [s for s in results if s.get("status") == filters["status"]]
        if filters.get("date_from"):
            try:
                d_from = _parse_dt(filters["date_from"])
                results = [s for s in results if _parse_dt(s["scheduled_at"]) >= d_from]
            except ValueError:
                pass
        if filters.get("date_to"):
            try:
                d_to = _parse_dt(filters["date_to"])
                results = [s for s in results if _parse_dt(s["scheduled_at"]) <= d_to]
            except ValueError:
                pass

        results.sort(key=lambda s: s.get("scheduled_at", ""))

        if not results:
            return "No showings found matching filters."

        summary = []
        for s in results:
            try:
                dt = _parse_dt(s["scheduled_at"])
                dt_fmt = dt.strftime("%b %d %I:%M %p")
            except (ValueError, KeyError):
                dt_fmt = s.get("scheduled_at", "unknown")
            summary.append(
                f"- {s['id']}: {dt_fmt} | Lead: {s.get('lead_id')} | "
                f"Property: {s.get('property_id')} | Agent: {s.get('agent_id')} | "
                f"Status: {s.get('status')}"
            )
        return f"Found {len(results)} showings:\n" + "\n".join(summary)

    def _check_conflicts(self, kwargs: dict) -> str:
        agent_id = kwargs.get("agent_id")
        dt_str = kwargs.get("scheduled_at")
        duration = kwargs.get("duration_minutes", 30)

        if not agent_id or not dt_str:
            return "Error: agent_id and scheduled_at are required for check_conflicts."

        try:
            dt = _parse_dt(dt_str)
        except ValueError:
            return f"Error: Invalid datetime format '{dt_str}'."

        showings = _load_json(SHOWINGS_FILE)
        agents = _load_json(AGENTS_FILE)
        agent = next((a for a in agents if a["id"] == agent_id), None)

        issues = []
        if agent:
            avail_check = self._check_agent_availability(agent, dt, duration)
            if avail_check:
                issues.append(avail_check)

        # Check overlapping showings
        for s in showings:
            if s.get("agent_id") != agent_id or s.get("status") == "cancelled":
                continue
            try:
                s_dt = _parse_dt(s["scheduled_at"])
                s_dur = s.get("duration_minutes", 30)
                s_end = s_dt + timedelta(minutes=s_dur + BUFFER_MINUTES)
                req_end = dt + timedelta(minutes=duration)
                if not (dt >= s_end or req_end <= s_dt - timedelta(minutes=BUFFER_MINUTES)):
                    issues.append(
                        f"Conflicts with showing {s['id']} at "
                        f"{s_dt.strftime('%I:%M %p')} ({s_dur} min)"
                    )
            except (ValueError, KeyError):
                continue

        if not issues:
            return f"No conflicts found for {agent_id} at {dt_str}."
        return "Conflicts detected:\n" + "\n".join(f"- {i}" for i in issues)

    def _check_agent_availability(self, agent: dict, dt: datetime, duration: int) -> str | None:
        day_name = dt.strftime("%A").lower()
        avail = agent.get("availability", {}).get(day_name, [])

        if not avail:
            return f"Error: Agent '{agent['id']}' is not available on {day_name}s."

        request_start = dt.strftime("%H:%M")
        end_dt = dt + timedelta(minutes=duration)
        request_end = end_dt.strftime("%H:%M")

        for slot in avail:
            if slot["start"] <= request_start and request_end <= slot["end"]:
                return None

        return (
            f"Error: Requested time {request_start}-{request_end} falls outside "
            f"agent's {day_name} availability: "
            + ", ".join(f"{s['start']}-{s['end']}" for s in avail)
        )

    def _find_conflicts(
        self, showings: list, agent_id: str, property_id: str,
        lead_id: str, dt: datetime, duration: int
    ) -> str | None:
        conflicts = []
        req_end = dt + timedelta(minutes=duration)

        for s in showings:
            if s.get("status") == "cancelled":
                continue
            try:
                s_dt = _parse_dt(s["scheduled_at"])
                s_dur = s.get("duration_minutes", 30)
                s_end = s_dt + timedelta(minutes=s_dur)
            except (ValueError, KeyError):
                continue

            # Agent conflict (with buffer)
            if s.get("agent_id") == agent_id:
                s_end_buf = s_end + timedelta(minutes=BUFFER_MINUTES)
                s_start_buf = s_dt - timedelta(minutes=BUFFER_MINUTES)
                if not (dt >= s_end_buf or req_end <= s_start_buf):
                    conflicts.append(f"Agent busy: showing {s['id']} at {s_dt.strftime('%I:%M %p')}")

            # Property conflict
            if s.get("property_id") == property_id:
                if not (dt >= s_end or req_end <= s_dt):
                    conflicts.append(f"Property busy: showing {s['id']} at {s_dt.strftime('%I:%M %p')}")

            # Lead conflict
            if s.get("lead_id") == lead_id:
                if not (dt >= s_end or req_end <= s_dt):
                    conflicts.append(f"Lead busy: showing {s['id']} at {s_dt.strftime('%I:%M %p')}")

        if conflicts:
            return "Scheduling conflicts:\n" + "\n".join(f"- {c}" for c in conflicts)
        return None
