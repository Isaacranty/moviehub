"""
CineSport Hub — Comprehensive Sports FastAPI Router
===================================================
Exposes endpoints for worldwide leagues, fixtures, standings, highlights, and team search.
"""

from __future__ import annotations

import httpx
from typing import Any, Optional
from fastapi import APIRouter, Query, HTTPException

from .leagues import get_all_leagues, get_league_by_id

router = APIRouter(prefix="/api/sports", tags=["Sports Worldwide Platform"])

@router.get("/leagues")
async def api_get_leagues(region: Optional[str] = None, type: Optional[str] = None):
    """Retrieve worldwide football leagues with regional and gender filtering."""
    leagues = get_all_leagues()
    if region:
        r_lower = region.lower()
        leagues = [l for l in leagues if r_lower in l["region"].lower() or r_lower in l["country"].lower()]
    if type:
        t_lower = type.lower()
        leagues = [l for l in leagues if l["type"].lower() == t_lower]
    return {"count": len(leagues), "leagues": leagues}


@router.get("/fixtures")
async def api_get_fixtures(league: str = Query("eng.1", description="League code e.g. eng.1")):
    """Fetch live match fixtures and scoreboards from ESPN."""
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{league}/scoreboard"
            res = await client.get(url)
            if res.status_code == 200:
                return res.json()
    except Exception as e:
        print("Fixtures fetch error:", e)
    raise HTTPException(status_code=502, detail="Could not fetch match fixtures from upstream sports provider.")


@router.get("/standings")
async def api_get_standings(league: str = Query("eng.1", description="League code"), season: Optional[str] = None):
    """Fetch league tables and standings for current or historical seasons."""
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            url = f"https://site.api.espn.com/apis/v2/sports/soccer/{league}/standings"
            if season and season != "2026":
                url += f"?season={season}"
            res = await client.get(url)
            if res.status_code == 200:
                return res.json()
    except Exception as e:
        print("Standings fetch error:", e)
    raise HTTPException(status_code=502, detail="Could not fetch standings from upstream sports provider.")


@router.get("/highlights")
async def api_get_highlights():
    """Fetch official match highlights feed from ScoreBat."""
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            res = await client.get("https://www.scorebat.com/video-api/v3/feed/")
            if res.status_code == 200:
                return res.json()
    except Exception as e:
        print("Highlights fetch error:", e)
    return {"response": []}


@router.get("/search")
async def api_search_sports(q: str = Query(..., description="Team, player, or league search query")):
    """Search matches, teams, and leagues worldwide."""
    q_lower = q.lower()
    matching_leagues = [l for l in get_all_leagues() if q_lower in l["name"].lower() or q_lower in l["country"].lower()]
    return {
        "query": q,
        "leagues": matching_leagues
    }
