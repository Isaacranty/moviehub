"""
CineSport Hub — Comprehensive Sports FastAPI Router
===================================================
Exposes live endpoints with no-cache headers, expiring TTL backend caching,
and real-time scoreboards.
"""

from __future__ import annotations

import os
import httpx
from typing import Any, Optional
from fastapi import APIRouter, Query, HTTPException
from fastapi.responses import JSONResponse

try:
    from backend.sports.leagues import get_all_leagues, get_league_by_id
    from backend.sports.live_engine import get_live_sports_data, get_current_iso_timestamp
    from backend.sports.iptv_catalog import get_football_channels, rank_channels_for_match
except ImportError:
    try:
        from sports.leagues import get_all_leagues, get_league_by_id
        from sports.live_engine import get_live_sports_data, get_current_iso_timestamp
        from sports.iptv_catalog import get_football_channels, rank_channels_for_match
    except ImportError:
        from .leagues import get_all_leagues, get_league_by_id
        from .live_engine import get_live_sports_data, get_current_iso_timestamp
        from .iptv_catalog import get_football_channels, rank_channels_for_match

router = APIRouter(prefix="/api/sports", tags=["Sports Worldwide Platform"])

def live_json_response(data: dict[str, Any], status_code: int = 200) -> JSONResponse:
    """Return JSON with strict no-cache headers for live sports data."""
    return JSONResponse(
        content=data,
        status_code=status_code,
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
            "Pragma": "no-cache",
            "Expires": "0"
        }
    )


@router.get("/live")
async def api_get_live_sports():
    """Central endpoint for real-time live scores and clocks."""
    data = await get_live_sports_data()
    return live_json_response(data)


@router.get("/match-channels")
async def api_get_match_channels(
    home: str = Query(..., description="Home team name"),
    away: str = Query(..., description="Away team name"),
    competition: Optional[str] = Query("Premier League", description="Competition name")
):
    """Smart channel discovery and ranking for a specific match fixture."""
    channels = rank_channels_for_match(home, away, competition)
    return live_json_response({
        "success": True,
        "home": home,
        "away": away,
        "competition": competition,
        "channels": channels
    })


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
async def api_get_fixtures(
    league: str = Query("eng.1", description="League code e.g. eng.1"),
    date: Optional[str] = Query(None, description="YYYY-MM-DD or YYYYMMDD")
):
    """Fetch live match fixtures and scoreboards from ESPN."""
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{league}/scoreboard"
            if date:
                clean_date = date.replace("-", "")
                url += f"?dates={clean_date}"
            res = await client.get(url)
            if res.status_code == 200:
                return live_json_response(res.json())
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
                return live_json_response(res.json())
    except Exception as e:
        print("Standings fetch error:", e)
    raise HTTPException(status_code=502, detail="Could not fetch standings from upstream sports provider.")


@router.get("/match/{fixture_id}/events")
async def api_get_match_events(fixture_id: str):
    """Fetch live match details and timeline events."""
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/all/summary?event={fixture_id}"
            res = await client.get(url)
            if res.status_code == 200:
                return live_json_response(res.json())
    except Exception as e:
        print("Match events error:", e)
    return live_json_response({"events": [], "message": "Match events unavailable"})


@router.get("/match/{fixture_id}/statistics")
async def api_get_match_statistics(fixture_id: str):
    """Fetch live match possession, shots, and corner statistics."""
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/all/summary?event={fixture_id}"
            res = await client.get(url)
            if res.status_code == 200:
                return live_json_response(res.json())
    except Exception as e:
        print("Match stats error:", e)
    return live_json_response({"statistics": [], "message": "Match statistics unavailable"})


@router.get("/highlights")
async def api_get_highlights():
    """Fetch official match highlights feed from ScoreBat."""
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            res = await client.get("https://www.scorebat.com/video-api/v3/feed/")
            if res.status_code == 200:
                return live_json_response(res.json())
    except Exception as e:
        print("Highlights fetch error:", e)
    return live_json_response({"response": []})


@router.get("/search")
async def api_search_sports(q: str = Query(..., description="Team, player, or league search query")):
    """Search matches, teams, and leagues worldwide."""
    q_lower = q.lower()
    matching_leagues = [l for l in get_all_leagues() if q_lower in l["name"].lower() or q_lower in l["country"].lower()]
    return live_json_response({
        "query": q,
        "leagues": matching_leagues
    })
