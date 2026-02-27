"""
realtor/api.py - FastAPI REST + WebSocket server for the Real Estate AI Agent.

Provides:
  - RESTful CRUD endpoints for all data collections (leads, properties, agents,
    showings, follow_ups) backed by the JSON store via tool classes.
  - Lead scoring endpoint that invokes the LeadScorerTool.
  - Daily analytics endpoint via the AnalyticsTool.
  - WebSocket endpoint at /ws/dashboard for broadcasting live updates to the
    frontend dashboard.
  - /health endpoint for Docker health-checks and load balancers.
  - Full CORS middleware so the frontend (on a different port) can call in.

Runs on port 18080 by default:
    python -m uvicorn realtor.api:app --host 0.0.0.0 --port 18080 --reload
"""

from __future__ import annotations

import asyncio
import json
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Load environment variables from .env (silently ignored if file is missing)
# ---------------------------------------------------------------------------
load_dotenv()

# ---------------------------------------------------------------------------
# Import tool classes from the realtor.tools package
# ---------------------------------------------------------------------------
from realtor.tools.lead_store import LeadStoreTool
from realtor.tools.property_store import PropertyStoreTool
from realtor.tools.agent_store import AgentStoreTool
from realtor.tools.lead_scorer import LeadScorerTool
from realtor.tools.showing_scheduler import ShowingSchedulerTool
from realtor.tools.follow_up import FollowUpTool
from realtor.tools.analytics import AnalyticsTool

# ---------------------------------------------------------------------------
# Instantiate tools (they are stateless; each call reads/writes JSON files)
# ---------------------------------------------------------------------------
lead_store = LeadStoreTool()
property_store = PropertyStoreTool()
agent_store = AgentStoreTool()
lead_scorer = LeadScorerTool()
showing_scheduler = ShowingSchedulerTool()
follow_up_tool = FollowUpTool()
analytics_tool = AnalyticsTool()


# ---------------------------------------------------------------------------
# WebSocket connection manager for live dashboard updates
# ---------------------------------------------------------------------------
class DashboardConnectionManager:
    """Manages active WebSocket connections for the /ws/dashboard endpoint."""

    def __init__(self) -> None:
        self._connections: list[WebSocket] = []
        self._lock = asyncio.Lock()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        async with self._lock:
            self._connections.append(ws)
        logger.info(f"Dashboard client connected. Total: {len(self._connections)}")

    async def disconnect(self, ws: WebSocket) -> None:
        async with self._lock:
            if ws in self._connections:
                self._connections.remove(ws)
        logger.info(f"Dashboard client disconnected. Total: {len(self._connections)}")

    async def broadcast(self, event: str, data: Any) -> None:
        """Send a JSON message to every connected dashboard client."""
        message = json.dumps({"event": event, "data": data, "timestamp": datetime.now(timezone.utc).isoformat()})
        async with self._lock:
            stale: list[WebSocket] = []
            for ws in self._connections:
                try:
                    await ws.send_text(message)
                except Exception:
                    stale.append(ws)
            for ws in stale:
                self._connections.remove(ws)

    @property
    def active_count(self) -> int:
        return len(self._connections)


ws_manager = DashboardConnectionManager()


# ---------------------------------------------------------------------------
# Pydantic request models
# ---------------------------------------------------------------------------
class LeadCreateRequest(BaseModel):
    """Body for POST /api/data/leads."""
    name: str = Field(..., description="Lead name (required)")
    email: Optional[str] = Field(None, description="Email address")
    phone: Optional[str] = Field(None, description="Phone number")
    whatsapp: Optional[str] = Field(None, description="WhatsApp number")
    source: Optional[str] = Field("manual", description="Lead source")
    budget_min: Optional[int] = Field(0, description="Minimum budget")
    budget_max: Optional[int] = Field(0, description="Maximum budget")
    preferred_locations: Optional[List[str]] = Field(default_factory=list, description="Preferred locations")
    property_type: Optional[str] = Field(None, description="Property type preference")
    bedrooms_min: Optional[int] = Field(None, description="Minimum bedrooms")
    assigned_agent_id: Optional[str] = Field(None, description="Assigned agent ID")
    channel_preference: Optional[str] = Field("email", description="Preferred contact channel")
    notes: Optional[str] = Field("", description="Additional notes")


class LeadScoreRequest(BaseModel):
    """Body for POST /api/data/leads/{id}/score."""
    # No fields required; the lead_id comes from the path.
    pass


class FollowUpCreateRequest(BaseModel):
    """Body for POST /api/data/follow_ups."""
    lead_id: str = Field(..., description="Target lead ID")
    agent_id: Optional[str] = Field(None, description="Sending agent ID")
    channel: Optional[str] = Field(None, description="Communication channel (email, sms, whatsapp, web)")
    template: Optional[str] = Field(None, description="Message template name")
    message_content: Optional[str] = Field(None, description="Custom message body (overrides template)")
    context: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Extra template variables")


class ShowingCreateRequest(BaseModel):
    """Body for POST /api/data/showings."""
    lead_id: str = Field(..., description="Lead ID")
    property_id: str = Field(..., description="Property ID")
    agent_id: str = Field(..., description="Agent ID")
    scheduled_at: str = Field(..., description="ISO datetime for the showing")
    duration_minutes: int = Field(30, ge=30, le=60, description="Duration in minutes (30-60)")
    notes: Optional[str] = Field("", description="Additional notes")


# ---------------------------------------------------------------------------
# Data-store path helper
# ---------------------------------------------------------------------------
DATA_DIR = Path(__file__).resolve().parent / "data" / "store"
COLLECTIONS = ("leads", "properties", "agents", "showings", "follow_ups")


def _load_collection(name: str) -> list[dict]:
    """Read a collection from its JSON file."""
    filepath = DATA_DIR / f"{name}.json"
    if not filepath.exists():
        return []
    with open(filepath, "r") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# Application lifecycle
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown hooks."""
    logger.info("Real Estate AI Agent API starting up")
    logger.info(f"Data store: {DATA_DIR}")
    logger.info(f"Collections: {', '.join(COLLECTIONS)}")
    # Ensure the store directory exists
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    yield
    logger.info("Real Estate AI Agent API shutting down")


# ---------------------------------------------------------------------------
# FastAPI application
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Real Estate AI Agent API",
    description=(
        "REST and WebSocket API for managing leads, properties, agents, "
        "showings, and follow-ups. Powers the realtor dashboard and "
        "integrates with the BusinessBot agent framework."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS - allow the frontend (and any local dev tool) to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:18080",
        "http://127.0.0.1:18080",
        # In production, replace with your actual frontend domain
        os.getenv("CORS_ORIGIN", "*"),
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ===========================================================================
# Health check
# ===========================================================================
@app.get("/health", tags=["system"])
async def health_check():
    """Liveness / readiness probe for Docker and load balancers."""
    return {
        "status": "healthy",
        "service": "realtor-ai-agent",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "websocket_clients": ws_manager.active_count,
    }


# ===========================================================================
# Generic collection reader: GET /api/data/{collection}
# ===========================================================================
@app.get("/api/data/{collection}", tags=["data"])
async def get_collection(
    collection: str,
    status: Optional[str] = Query(None, description="Filter by status field"),
    agent_id: Optional[str] = Query(None, description="Filter by agent_id / assigned_agent_id / listing_agent_id"),
    limit: int = Query(100, ge=1, le=1000, description="Max records to return"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
):
    """
    Retrieve all records from a data collection.

    Supported collections: leads, properties, agents, showings, follow_ups.
    Supports optional query-string filters for status and agent_id, plus
    limit/offset pagination.
    """
    if collection not in COLLECTIONS:
        raise HTTPException(
            status_code=404,
            detail=f"Collection '{collection}' not found. Available: {', '.join(COLLECTIONS)}",
        )

    records = _load_collection(collection)

    # Apply lightweight query filters
    if status:
        records = [
            r for r in records
            if r.get("status") == status or r.get("listing_status") == status
        ]
    if agent_id:
        records = [
            r for r in records
            if r.get("agent_id") == agent_id
            or r.get("assigned_agent_id") == agent_id
            or r.get("listing_agent_id") == agent_id
        ]

    total = len(records)
    records = records[offset : offset + limit]

    return {
        "collection": collection,
        "total": total,
        "offset": offset,
        "limit": limit,
        "count": len(records),
        "data": records,
    }


# ===========================================================================
# Create lead: POST /api/data/leads
# ===========================================================================
@app.post("/api/data/leads", tags=["leads"])
async def create_lead(body: LeadCreateRequest):
    """
    Create a new lead via the LeadStoreTool.

    Only the name field is required; all other fields are optional.
    The new lead starts with status "new" and no intent score.
    """
    data = body.model_dump(exclude_none=True)
    result_str = await lead_store.execute(action="create", data=data)

    if result_str.startswith("Error"):
        raise HTTPException(status_code=400, detail=result_str)

    # Parse the created lead from the result to broadcast
    try:
        # Result format: "Lead created successfully:\n{json}"
        json_part = result_str.split("\n", 1)[1]
        created_lead = json.loads(json_part)
    except (IndexError, json.JSONDecodeError):
        created_lead = {"raw": result_str}

    await ws_manager.broadcast("lead_created", created_lead)

    return {"status": "ok", "detail": result_str, "lead": created_lead}


# ===========================================================================
# Lead scoring: POST /api/data/leads/{id}/score
# ===========================================================================
@app.post("/api/data/leads/{lead_id}/score", tags=["leads"])
async def score_lead(lead_id: str):
    """
    Score a lead's purchase intent using the LeadScorerTool.

    Returns the score (0-100), label (high/medium/low), confidence,
    contributing factors, and a recommended next action.
    """
    result_str = await lead_scorer.execute(action="score", lead_id=lead_id)

    # The tool returns an error string on failure
    if result_str.startswith("Error"):
        raise HTTPException(status_code=400, detail=result_str)

    try:
        result = json.loads(result_str)
    except json.JSONDecodeError:
        # Fallback: return the raw string
        result = {"raw": result_str}

    # Broadcast the scoring event to connected dashboards
    await ws_manager.broadcast("lead_scored", {
        "lead_id": lead_id,
        "score": result.get("score"),
        "label": result.get("label"),
    })

    return result


# ===========================================================================
# Create follow-up: POST /api/data/follow_ups
# ===========================================================================
@app.post("/api/data/follow_ups", tags=["follow_ups"])
async def create_follow_up(body: FollowUpCreateRequest):
    """
    Create and record a follow-up message.

    If `template` is provided (without `message_content`), the tool will first
    generate the message from the template, then record it as sent.
    If `message_content` is provided, it is recorded directly.
    """
    # If a template is specified without explicit content, generate first
    if body.template and not body.message_content:
        gen_result = await follow_up_tool.execute(
            action="generate",
            lead_id=body.lead_id,
            agent_id=body.agent_id,
            template=body.template,
            channel=body.channel,
            context=body.context or {},
        )
        if gen_result.startswith("Error"):
            raise HTTPException(status_code=400, detail=gen_result)

        # Extract the generated message from between the --- markers
        lines = gen_result.split("\n")
        in_message = False
        message_lines: list[str] = []
        for line in lines:
            if line.strip() == "---":
                in_message = not in_message
                continue
            if in_message:
                message_lines.append(line)
        message_content = "\n".join(message_lines).strip() or gen_result
    else:
        message_content = body.message_content or ""

    if not message_content:
        raise HTTPException(status_code=400, detail="Either 'template' or 'message_content' must be provided.")

    # Record the follow-up via the tool
    send_result = await follow_up_tool.execute(
        action="send",
        lead_id=body.lead_id,
        agent_id=body.agent_id,
        channel=body.channel,
        message_content=message_content,
        template=body.template or "custom",
    )

    if send_result.startswith("Error"):
        raise HTTPException(status_code=400, detail=send_result)

    # Broadcast to dashboards
    await ws_manager.broadcast("follow_up_created", {
        "lead_id": body.lead_id,
        "channel": body.channel,
        "template": body.template,
    })

    return {"status": "ok", "detail": send_result}


# ===========================================================================
# Schedule showing: POST /api/data/showings
# ===========================================================================
@app.post("/api/data/showings", tags=["showings"])
async def create_showing(body: ShowingCreateRequest):
    """
    Schedule a new property showing.

    Performs conflict detection against agent availability and existing
    showings before confirming the booking.
    """
    result_str = await showing_scheduler.execute(
        action="schedule",
        lead_id=body.lead_id,
        property_id=body.property_id,
        agent_id=body.agent_id,
        scheduled_at=body.scheduled_at,
        duration_minutes=body.duration_minutes,
        notes=body.notes or "",
    )

    if result_str.startswith("Error") or result_str.startswith("Scheduling conflicts"):
        raise HTTPException(status_code=400, detail=result_str)

    # Broadcast to dashboards
    await ws_manager.broadcast("showing_scheduled", {
        "lead_id": body.lead_id,
        "property_id": body.property_id,
        "agent_id": body.agent_id,
        "scheduled_at": body.scheduled_at,
    })

    return {"status": "ok", "detail": result_str}


# ===========================================================================
# Cancel showing: POST /api/data/showings/{showing_id}/cancel
# ===========================================================================
@app.post("/api/data/showings/{showing_id}/cancel", tags=["showings"])
async def cancel_showing(showing_id: str, reason: str = "Cancelled via dashboard"):
    """Cancel a scheduled showing."""
    result_str = await showing_scheduler.execute(
        action="cancel",
        showing_id=showing_id,
        cancel_reason=reason,
    )

    if result_str.startswith("Error"):
        raise HTTPException(status_code=400, detail=result_str)

    await ws_manager.broadcast("showing_cancelled", {
        "showing_id": showing_id,
    })

    return {"status": "ok", "detail": result_str}


class RescheduleRequest(BaseModel):
    scheduled_at: str = Field(..., description="New ISO 8601 datetime for the showing")


@app.post("/api/data/showings/{showing_id}/reschedule", tags=["showings"])
async def reschedule_showing(showing_id: str, body: RescheduleRequest):
    """Reschedule an existing showing to a new date/time."""
    result_str = await showing_scheduler.execute(
        action="reschedule",
        showing_id=showing_id,
        scheduled_at=body.scheduled_at,
    )

    if result_str.startswith("Error"):
        raise HTTPException(status_code=400, detail=result_str)

    await ws_manager.broadcast("showing_rescheduled", {
        "showing_id": showing_id,
        "new_datetime": body.scheduled_at,
    })

    return {"status": "ok", "detail": result_str}


# ===========================================================================
# Daily analytics: GET /api/data/analytics/daily
# ===========================================================================
@app.get("/api/data/analytics/daily", tags=["analytics"])
async def daily_analytics(
    date_from: Optional[str] = Query(None, description="Start date (ISO format)"),
    date_to: Optional[str] = Query(None, description="End date (ISO format)"),
    report: str = Query("daily_summary", description="Report type: daily_summary, lead_pipeline, agent_performance, showing_report, channel_effectiveness"),
):
    """
    Generate an analytics report for the real estate team.

    Supported report types:
      - daily_summary (default): Full pipeline overview with alerts
      - lead_pipeline: Lead funnel by status stage
      - agent_performance: Per-agent metrics table
      - showing_report: Showing statistics for the period
      - channel_effectiveness: Follow-up channel comparison
    """
    valid_reports = ("daily_summary", "lead_pipeline", "agent_performance", "showing_report", "channel_effectiveness")
    if report not in valid_reports:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid report type '{report}'. Choose from: {', '.join(valid_reports)}",
        )

    kwargs: Dict[str, Any] = {"action": report}
    if date_from:
        kwargs["date_from"] = date_from
    if date_to:
        kwargs["date_to"] = date_to

    result_str = await analytics_tool.execute(**kwargs)

    if result_str.startswith("Error"):
        raise HTTPException(status_code=400, detail=result_str)

    return {
        "report_type": report,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "content": result_str,
    }


# ===========================================================================
# WebSocket: /ws/dashboard
# ===========================================================================
@app.websocket("/ws/dashboard")
async def ws_dashboard(ws: WebSocket):
    """
    WebSocket endpoint for real-time dashboard updates.

    On connect, sends a snapshot of all collections. After that, listens
    for incoming messages (reserved for future client-to-server commands)
    and broadcasts server-side events (lead_scored, showing_scheduled,
    follow_up_created, etc.) to all connected clients.
    """
    await ws_manager.connect(ws)

    try:
        # Send an initial snapshot so newly connected dashboards are hydrated
        snapshot: Dict[str, Any] = {}
        for coll in COLLECTIONS:
            snapshot[coll] = _load_collection(coll)
        await ws.send_text(json.dumps({
            "event": "snapshot",
            "data": snapshot,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }))

        # Keep the connection alive and listen for client messages
        while True:
            raw = await ws.receive_text()
            # Reserved for future use: client can send commands like
            # {"action": "refresh"} to trigger a fresh snapshot.
            try:
                msg = json.loads(raw)
                if msg.get("action") == "refresh":
                    snapshot = {}
                    for coll in COLLECTIONS:
                        snapshot[coll] = _load_collection(coll)
                    await ws.send_text(json.dumps({
                        "event": "snapshot",
                        "data": snapshot,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    }))
                elif msg.get("action") == "ping":
                    await ws.send_text(json.dumps({
                        "event": "pong",
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    }))
            except json.JSONDecodeError:
                pass  # Ignore malformed messages

    except WebSocketDisconnect:
        pass
    except Exception as exc:
        logger.error(f"WebSocket error: {exc}")
    finally:
        await ws_manager.disconnect(ws)


# ===========================================================================
# Additional convenience endpoints
# ===========================================================================
@app.get("/api/data/{collection}/{item_id}", tags=["data"])
async def get_item(collection: str, item_id: str):
    """
    Retrieve a single record by ID from a collection.
    """
    if collection not in COLLECTIONS:
        raise HTTPException(
            status_code=404,
            detail=f"Collection '{collection}' not found.",
        )

    records = _load_collection(collection)
    item = next((r for r in records if r.get("id") == item_id), None)
    if not item:
        raise HTTPException(status_code=404, detail=f"Item '{item_id}' not found in '{collection}'.")
    return item


@app.post("/api/data/leads/{lead_id}/score_all", tags=["leads"])
async def score_all_leads(lead_id: str = "all"):
    """
    Score all unscored leads at once. The path parameter is ignored;
    this endpoint always processes every lead without a score.
    """
    result_str = await lead_scorer.execute(action="score_all")

    if result_str.startswith("Error"):
        raise HTTPException(status_code=400, detail=result_str)

    await ws_manager.broadcast("leads_scored_bulk", {"detail": result_str})

    return {"status": "ok", "detail": result_str}


# ===========================================================================
# Module-level entry point (for `python -m realtor.api`)
# ===========================================================================
if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("WEB_PORT", "18080"))
    host = os.getenv("WEB_HOST", "0.0.0.0")
    logger.info(f"Starting Realtor AI Agent API on {host}:{port}")
    uvicorn.run(
        "realtor.api:app",
        host=host,
        port=port,
        reload=True,
        log_level="info",
    )
