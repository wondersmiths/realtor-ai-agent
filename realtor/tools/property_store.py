"""Property Store Tool - CRUD operations for property listings with search/filter."""

import json
import fcntl
from datetime import datetime, timezone
from typing import Any
from pathlib import Path

from realtor.tools.base_shim import Tool

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "store"
PROPERTIES_FILE = DATA_DIR / "properties.json"


def _load_properties() -> list[dict]:
    if not PROPERTIES_FILE.exists():
        return []
    with open(PROPERTIES_FILE, "r") as f:
        return json.load(f)


def _save_properties(properties: list[dict]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp = PROPERTIES_FILE.with_suffix(".tmp")
    with open(tmp, "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        json.dump(properties, f, indent=2, default=str)
        fcntl.flock(f, fcntl.LOCK_UN)
    tmp.replace(PROPERTIES_FILE)


class PropertyStoreTool(Tool):
    @property
    def name(self) -> str:
        return "property_store"

    @property
    def description(self) -> str:
        return (
            "Manage property listings. Actions: list (all properties), get (by id), "
            "create (new listing), update (modify listing), delete (remove listing), "
            "search (filter by price range, bedrooms, bathrooms, city, type, features, status, neighborhood)."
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
                    "description": "Property ID (required for get, update, delete).",
                },
                "data": {
                    "type": "object",
                    "description": "Property data for create/update. Fields: mls_number, address, city, state, zip, price, type, bedrooms, bathrooms, sqft, year_built, description, features, listing_status, listing_agent_id, neighborhood, lot_size_sqft, hoa_monthly.",
                },
                "filters": {
                    "type": "object",
                    "description": "Search filters. Fields: price_min, price_max, bedrooms_min, bathrooms_min, city, type, features, listing_status, neighborhood, listing_agent_id.",
                },
            },
            "required": ["action"],
        }

    async def execute(self, **kwargs: Any) -> str:
        action = kwargs.get("action")
        prop_id = kwargs.get("id")
        data = kwargs.get("data", {})
        filters = kwargs.get("filters", {})

        if action == "list":
            return self._list_properties()
        elif action == "get":
            return self._get_property(prop_id)
        elif action == "create":
            return self._create_property(data)
        elif action == "update":
            return self._update_property(prop_id, data)
        elif action == "delete":
            return self._delete_property(prop_id)
        elif action == "search":
            return self._search_properties(filters)
        else:
            return f"Error: Unknown action '{action}'"

    def _list_properties(self) -> str:
        props = _load_properties()
        if not props:
            return "No properties found."
        summary = []
        for p in props:
            summary.append(
                f"- {p['id']}: {p['address']}, {p.get('city', '')} | "
                f"${p.get('price', 0):,} | {p.get('bedrooms', '?')}bd/{p.get('bathrooms', '?')}ba | "
                f"{p.get('sqft', '?')} sqft | {p.get('listing_status', 'unknown')} | "
                f"{p.get('neighborhood', '')}"
            )
        return f"Found {len(props)} properties:\n" + "\n".join(summary)

    def _get_property(self, prop_id: str) -> str:
        if not prop_id:
            return "Error: 'id' is required for get action."
        props = _load_properties()
        prop = next((p for p in props if p["id"] == prop_id), None)
        if not prop:
            return f"Error: Property '{prop_id}' not found."
        return json.dumps(prop, indent=2, default=str)

    def _create_property(self, data: dict) -> str:
        if not data or not data.get("address"):
            return "Error: 'data' with at least 'address' is required for create."
        props = _load_properties()
        max_num = 0
        for p in props:
            try:
                num = int(p["id"].split("_")[1])
                max_num = max(max_num, num)
            except (IndexError, ValueError):
                pass
        new_id = f"prop_{max_num + 1:03d}"
        prop = {
            "id": new_id,
            "mls_number": data.get("mls_number", f"MLS-2026-{max_num + 1:03d}"),
            "address": data["address"],
            "city": data.get("city", ""),
            "state": data.get("state", ""),
            "zip": data.get("zip", ""),
            "price": data.get("price", 0),
            "type": data.get("type", "single_family"),
            "bedrooms": data.get("bedrooms", 0),
            "bathrooms": data.get("bathrooms", 0),
            "sqft": data.get("sqft", 0),
            "year_built": data.get("year_built"),
            "description": data.get("description", ""),
            "features": data.get("features", []),
            "listing_status": data.get("listing_status", "active"),
            "listing_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            "listing_agent_id": data.get("listing_agent_id"),
            "neighborhood": data.get("neighborhood", ""),
            "lot_size_sqft": data.get("lot_size_sqft"),
            "hoa_monthly": data.get("hoa_monthly"),
            "photos_url": data.get("photos_url"),
        }
        props.append(prop)
        _save_properties(props)
        return f"Property created successfully:\n{json.dumps(prop, indent=2, default=str)}"

    def _update_property(self, prop_id: str, data: dict) -> str:
        if not prop_id:
            return "Error: 'id' is required for update."
        if not data:
            return "Error: 'data' is required for update."
        props = _load_properties()
        idx = next((i for i, p in enumerate(props) if p["id"] == prop_id), None)
        if idx is None:
            return f"Error: Property '{prop_id}' not found."
        for key, val in data.items():
            if key != "id":
                props[idx][key] = val
        _save_properties(props)
        return f"Property '{prop_id}' updated:\n{json.dumps(props[idx], indent=2, default=str)}"

    def _delete_property(self, prop_id: str) -> str:
        if not prop_id:
            return "Error: 'id' is required for delete."
        props = _load_properties()
        original_len = len(props)
        props = [p for p in props if p["id"] != prop_id]
        if len(props) == original_len:
            return f"Error: Property '{prop_id}' not found."
        _save_properties(props)
        return f"Property '{prop_id}' deleted successfully."

    def _search_properties(self, filters: dict) -> str:
        props = _load_properties()
        results = props

        if filters.get("price_min") is not None:
            results = [p for p in results if (p.get("price") or 0) >= filters["price_min"]]
        if filters.get("price_max") is not None:
            results = [p for p in results if (p.get("price") or 0) <= filters["price_max"]]
        if filters.get("bedrooms_min") is not None:
            results = [p for p in results if (p.get("bedrooms") or 0) >= filters["bedrooms_min"]]
        if filters.get("bathrooms_min") is not None:
            results = [p for p in results if (p.get("bathrooms") or 0) >= filters["bathrooms_min"]]
        if filters.get("city"):
            city = filters["city"].lower()
            results = [p for p in results if city in (p.get("city") or "").lower()]
        if filters.get("type"):
            results = [p for p in results if p.get("type") == filters["type"]]
        if filters.get("features"):
            wanted = filters["features"] if isinstance(filters["features"], list) else [filters["features"]]
            results = [
                p for p in results
                if any(f in (p.get("features") or []) for f in wanted)
            ]
        if filters.get("listing_status"):
            results = [p for p in results if p.get("listing_status") == filters["listing_status"]]
        if filters.get("neighborhood"):
            nb = filters["neighborhood"].lower()
            results = [p for p in results if nb in (p.get("neighborhood") or "").lower()]
        if filters.get("listing_agent_id"):
            results = [p for p in results if p.get("listing_agent_id") == filters["listing_agent_id"]]

        if not results:
            return "No properties match the given filters."
        summary = []
        for p in results:
            summary.append(
                f"- {p['id']}: {p['address']}, {p.get('city', '')} | "
                f"${p.get('price', 0):,} | {p.get('bedrooms', '?')}bd/{p.get('bathrooms', '?')}ba | "
                f"{p.get('neighborhood', '')}"
            )
        return f"Found {len(results)} matching properties:\n" + "\n".join(summary)
