"""
CineSport Hub — Unified Multi-Provider Sports Aggregator
=========================================================
Aggregates real-time football data across API-Football, Football-Data.org,
OpenLigaDB, SportScore, and TheSportsDB.
"""

from __future__ import annotations

import asyncio
import os
import time
from typing import Any, Optional
import httpx
from fastapi import APIRouter, Query, HTTPException

router = APIRouter(prefix="/api/sports/providers", tags=["Sports Providers Aggregator"])

API_FOOTBALL_KEY = os.getenv("API_FOOTBALL_KEY", "7065e75677b14eca56e91138d0af4c4c").strip()
FOOTBALL_DATA_TOKEN = os.getenv("FOOTBALL_DATA_TOKEN", "10cfcf7da6164b3299e03606542daf02").strip()
API_FOOTBALL_BASE = "https://v3.football.api-sports.io"
FOOTBALL_DATA_BASE = "https://api.football-data.org/v4"
OPENLIGADB_BASE = "https://api.openligadb.de"
THESPORTSDB_BASE = "https://www.thesportsdb.com/api/v1/json/3"

CACHE_TTL = 60
_cache: dict[str, tuple[float, Any]] = {}
_cache_lock = asyncio.Lock()


@router.get("/live")
async def get_api_football_live():
    """Fetch real-time live matches from API-Football V3."""
    headers = {
        "x-apisports-key": API_FOOTBALL_KEY,
        "x-rapidapi-host": "v3.football.api-sports.io"
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            res = await client.get(f"{API_FOOTBALL_BASE}/fixtures?live=all", headers=headers)
            if res.status_code == 200:
                return res.json()
    except Exception as e:
        print("API-Football live error:", e)

    return {"response": []}


@router.get("/football-data/matches")
async def get_football_data_matches(competition: str = Query("PL", description="Competition code e.g. PL, CL, SA")):
    """Fetch fixtures & matches from Football-Data.org using authorized token."""
    headers = {
        "X-Auth-Token": FOOTBALL_DATA_TOKEN
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            res = await client.get(f"{FOOTBALL_DATA_BASE}/competitions/{competition}/matches", headers=headers)
            if res.status_code == 200:
                return res.json()
    except Exception as e:
        print("Football-Data.org error:", e)

    return {"matches": []}


@router.get("/openliga/{league}/{season}")
async def get_openligadb_fixtures(league: str = "bl1", season: str = "2025"):
    """Fetch fixtures & scores from OpenLigaDB."""
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            res = await client.get(f"{OPENLIGADB_BASE}/getmatchdata/{league}/{season}")
            if res.status_code == 200:
                return res.json()
    except Exception as e:
        print("OpenLigaDB error:", e)

    return []


@router.get("/thesportsdb/search")
async def get_thesportsdb_team(team: str = Query(..., description="Team name")):
    """Search team metadata and logo from TheSportsDB."""
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            res = await client.get(f"{THESPORTSDB_BASE}/searchteams.php?t={team}")
            if res.status_code == 200:
                return res.json()
    except Exception as e:
        print("TheSportsDB error:", e)

    return {"teams": None}
