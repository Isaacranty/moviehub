"""
CineSport Hub — Worldwide Broadcasters Directory API
===================================================
Exposes endpoints to query international sports networks, streaming apps,
regional availability, and access types.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional
from fastapi import APIRouter, Query

router = APIRouter(prefix="/api/broadcasters", tags=["Broadcasters"])

DATA_FILE = Path(__file__).parent / "broadcasters.json"


def _load_broadcasters() -> list[dict[str, Any]]:
    if not DATA_FILE.exists():
        return []
    try:
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except Exception:
        return []


@router.get("/")
async def get_broadcasters(
    region: Optional[str] = Query(None, description="Filter by region (e.g. Sub-Saharan Africa, UK, Global)"),
    sport: Optional[str] = Query(None, description="Filter by sport (e.g. Football, Cricket)"),
    access_type: Optional[str] = Query(None, description="Filter by access type (Free, Subscription)"),
):
    """Retrieve worldwide sports broadcasters with optional filtering."""
    data = _load_broadcasters()

    if region:
        r_lower = region.lower()
        data = [x for x in data if r_lower in x.get("region", "").lower()]

    if sport:
        s_lower = sport.lower()
        data = [x for x in data if any(s_lower in s.lower() for s in x.get("sports", []))]

    if access_type:
        a_lower = access_type.lower()
        data = [x for x in data if a_lower in x.get("access_type", "").lower()]

    return {
        "count": len(data),
        "broadcasters": data,
    }
