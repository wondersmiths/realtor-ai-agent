"""Lead Scorer Tool - AI-driven intent scoring for leads."""

import json
from typing import Any
from pathlib import Path
from datetime import datetime, timezone

from realtor.tools.base_shim import Tool

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "store"


def _load_json(filename: str) -> list[dict]:
    filepath = DATA_DIR / filename
    if not filepath.exists():
        return []
    with open(filepath, "r") as f:
        return json.load(f)


def _save_leads(leads: list[dict]) -> None:
    import fcntl
    filepath = DATA_DIR / "leads.json"
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp = filepath.with_suffix(".tmp")
    with open(tmp, "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        json.dump(leads, f, indent=2, default=str)
        fcntl.flock(f, fcntl.LOCK_UN)
    tmp.replace(filepath)


class LeadScorerTool(Tool):
    @property
    def name(self) -> str:
        return "lead_scorer"

    @property
    def description(self) -> str:
        return (
            "Score a lead's purchase intent using weighted criteria. "
            "Analyzes pre-approval status, urgency, engagement, viewings, budget clarity, "
            "and channel activity. Returns score (0-100), label (high/medium/low), "
            "confidence (0-1), factors, and recommended next action. "
            "Use action 'score' with a lead_id, or 'score_all' to score all unscored leads."
        )

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["score", "score_all"],
                    "description": "'score' for single lead, 'score_all' for all unscored leads.",
                },
                "lead_id": {
                    "type": "string",
                    "description": "Lead ID to score (required for 'score' action).",
                },
            },
            "required": ["action"],
        }

    async def execute(self, **kwargs: Any) -> str:
        action = kwargs.get("action")
        lead_id = kwargs.get("lead_id")

        if action == "score":
            if not lead_id:
                return "Error: 'lead_id' is required for score action."
            return self._score_lead(lead_id)
        elif action == "score_all":
            return self._score_all()
        else:
            return f"Error: Unknown action '{action}'"

    def _score_lead(self, lead_id: str) -> str:
        leads = _load_json("leads.json")
        lead = next((l for l in leads if l["id"] == lead_id), None)
        if not lead:
            return f"Error: Lead '{lead_id}' not found."

        showings = _load_json("showings.json")
        follow_ups = _load_json("follow_ups.json")

        result = self._compute_score(lead, showings, follow_ups)

        # Save score back to lead
        for i, l in enumerate(leads):
            if l["id"] == lead_id:
                leads[i]["intent_score"] = result["score"]
                leads[i]["intent_label"] = result["label"]
                leads[i]["confidence"] = result["confidence"]
                leads[i]["updated_at"] = datetime.now(timezone.utc).isoformat()
                break
        _save_leads(leads)

        return json.dumps(result, indent=2)

    def _score_all(self) -> str:
        leads = _load_json("leads.json")
        showings = _load_json("showings.json")
        follow_ups = _load_json("follow_ups.json")

        results = []
        for lead in leads:
            if lead.get("intent_score") is not None:
                continue
            result = self._compute_score(lead, showings, follow_ups)
            lead["intent_score"] = result["score"]
            lead["intent_label"] = result["label"]
            lead["confidence"] = result["confidence"]
            lead["updated_at"] = datetime.now(timezone.utc).isoformat()
            results.append({"lead_id": lead["id"], "name": lead["name"], **result})

        if not results:
            return "All leads already have scores."

        _save_leads(leads)
        summary = []
        for r in results:
            summary.append(
                f"- {r['lead_id']} ({r['name']}): {r['score']}/100 "
                f"[{r['label']}] (confidence: {r['confidence']:.2f})"
            )
        return f"Scored {len(results)} leads:\n" + "\n".join(summary)

    def _compute_score(self, lead: dict, showings: list, follow_ups: list) -> dict:
        score = 0
        factors = []
        data_points = 0

        tags = [t.lower() for t in (lead.get("tags") or [])]

        # Pre-approval (+20)
        if "pre-approved" in tags:
            score += 20
            factors.append("Pre-approved for mortgage (+20)")
            data_points += 1

        # Cash buyer (+15)
        if "cash-buyer" in tags:
            score += 15
            factors.append("Cash buyer - no financing contingency (+15)")
            data_points += 1

        # Urgency (+15)
        if "urgent" in tags or any(
            kw in (lead.get("notes") or "").lower()
            for kw in ["relocat", "must move", "lease ending", "school year", "deadline"]
        ):
            score += 15
            factors.append("Urgency signals detected (+15)")
            data_points += 1

        # Budget clarity (+10)
        budget_min = lead.get("budget_min", 0) or 0
        budget_max = lead.get("budget_max", 0) or 0
        if budget_min > 0 and budget_max > 0:
            score += 10
            factors.append(f"Clear budget range: ${budget_min:,}-${budget_max:,} (+10)")
            data_points += 1

        # Specific requirements (+5)
        if lead.get("preferred_locations") and lead.get("property_type") and lead.get("bedrooms_min"):
            score += 5
            factors.append("Specific property requirements defined (+5)")
            data_points += 1

        # Showings (+10 each, max 30)
        lead_showings = [
            s for s in showings
            if s.get("lead_id") == lead["id"] and s.get("status") in ("completed", "scheduled")
        ]
        showing_points = min(len(lead_showings) * 10, 30)
        if showing_points > 0:
            score += showing_points
            factors.append(f"{len(lead_showings)} showings attended/scheduled (+{showing_points})")
            data_points += 1

        # Follow-up responses (+10 per response)
        lead_fus = [f for f in follow_ups if f.get("lead_id") == lead["id"]]
        responses = sum(1 for f in lead_fus if f.get("response_received"))
        response_points = min(responses * 10, 20)
        if response_points > 0:
            score += response_points
            factors.append(f"{responses} follow-up responses (+{response_points})")
            data_points += 1

        # Engagement recency (+10)
        if lead.get("last_contacted"):
            try:
                last = datetime.fromisoformat(lead["last_contacted"].replace("Z", "+00:00"))
                days_since = (datetime.now(timezone.utc) - last).days
                if days_since <= 3:
                    score += 10
                    factors.append(f"Recent engagement ({days_since} days ago) (+10)")
                    data_points += 1
                elif days_since <= 7:
                    score += 5
                    factors.append(f"Moderately recent engagement ({days_since} days ago) (+5)")
                    data_points += 1
            except ValueError:
                pass

        # Multi-channel engagement (+5)
        channels_used = set(f.get("channel") for f in lead_fus if f.get("channel"))
        if len(channels_used) > 1:
            score += 5
            factors.append(f"Multi-channel engagement: {', '.join(channels_used)} (+5)")
            data_points += 1

        # Status adjustments
        if lead.get("status") == "under_contract":
            score = max(score, 90)
            factors.append("Already under contract (score floor: 90)")
        elif lead.get("status") == "cold":
            score = min(score, 35)
            factors.append("Cold lead status (score cap: 35)")

        # Cap at 100
        score = min(score, 100)

        # Determine label
        if score >= 75:
            label = "high"
        elif score >= 40:
            label = "medium"
        else:
            label = "low"

        # Confidence based on data points available
        confidence = min(data_points / 6, 1.0)
        confidence = round(confidence, 2)

        # Recommended action
        if label == "high":
            if not lead_showings:
                action = "Schedule a property showing immediately"
            else:
                action = "Prioritize follow-up; prepare comparative market analysis"
        elif label == "medium":
            if not lead_fus:
                action = "Send initial contact message with property matches"
            else:
                action = "Send property match update and gauge timeline"
        else:
            if lead.get("follow_up_count", 0) >= 5:
                action = "Move to long-term nurture campaign"
            else:
                action = "Send re-engagement message with new listings"

        return {
            "lead_id": lead["id"],
            "name": lead["name"],
            "score": score,
            "label": label,
            "confidence": confidence,
            "factors": factors,
            "recommended_action": action,
        }
