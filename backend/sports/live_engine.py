"""
CineSport Hub — Central Live-Data Engine & Expiring Cache
=========================================================
Handles real-time fetching, validation, TTL caching, stale-data marking,
and API-Football integration with ArenaHub-style player portraits.
"""

from __future__ import annotations

import asyncio
import os
import time
from datetime import datetime, timezone
from typing import Any, Optional
import httpx

API_FOOTBALL_KEY = os.getenv("API_FOOTBALL_KEY", "7065e75677b14eca56e91138d0af4c4c").strip()
API_FOOTBALL_BASE = "https://v3.football.api-sports.io"

CACHE_TTL = {
    "live": 20,        # 20 seconds for live scores
    "fixtures": 180,   # 3 minutes for fixtures
    "standings": 1800, # 30 minutes for standings
    "profiles": 43200  # 12 hours for profiles
}

_live_cache: dict[str, dict[str, Any]] = {}
_cache_lock = asyncio.Lock()

TEAM_PLAYER_PORTRAITS = {
    "al shabab": "https://a.espncdn.com/combiner/i?img=/i/headshots/soccer/players/full/125868.png&w=350&h=450",
    "al hilal": "https://a.espncdn.com/combiner/i?img=/i/headshots/soccer/players/full/238067.png&w=350&h=450",
    "arsenal": "https://a.espncdn.com/combiner/i?img=/i/headshots/soccer/players/full/253995.png&w=350&h=450",
    "manchester united": "https://a.espncdn.com/combiner/i?img=/i/headshots/soccer/players/full/125868.png&w=350&h=450",
    "manchester city": "https://a.espncdn.com/combiner/i?img=/i/headshots/soccer/players/full/238067.png&w=350&h=450",
    "liverpool": "https://a.espncdn.com/combiner/i?img=/i/headshots/soccer/players/full/173887.png&w=350&h=450",
    "real madrid": "https://a.espncdn.com/combiner/i?img=/i/headshots/soccer/players/full/231362.png&w=350&h=450",
    "barcelona": "https://a.espncdn.com/combiner/i?img=/i/headshots/soccer/players/full/126414.png&w=350&h=450",
    "chelsea": "https://a.espncdn.com/combiner/i?img=/i/headshots/soccer/players/full/245809.png&w=350&h=450",
    "brighton": "https://a.espncdn.com/combiner/i?img=/i/headshots/soccer/players/full/139268.png&w=350&h=450"
}


def get_current_iso_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_player_portrait(team_name: str, fallback_logo: str) -> dict[str, str]:
    norm = (team_name or "").lower()
    for key, url in TEAM_PLAYER_PORTRAITS.items():
        if key in norm:
            return {"name": f"{team_name} Star", "image": url}
    return {"name": f"{team_name} Squad", "image": fallback_logo or "https://a.espncdn.com/combiner/i?img=/i/headshots/soccer/players/full/125868.png&w=350&h=450"}


async def fetch_live_matches_from_provider() -> list[dict[str, Any]]:
    """Fetch raw live matches from API-Football V3 with player portraits."""
    if not API_FOOTBALL_KEY:
        return []

    headers = {
        "x-apisports-key": API_FOOTBALL_KEY,
        "x-rapidapi-host": "v3.football.api-sports.io"
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        res = await client.get(f"{API_FOOTBALL_BASE}/fixtures?live=all", headers=headers)
        if res.status_code == 200:
            data = res.json()
            raw_fixtures = data.get("response", [])
            matches = []
            for item in raw_fixtures:
                fixture = item.get("fixture", {})
                teams = item.get("teams", {})
                goals = item.get("goals", {})
                league = item.get("league", {})
                status = fixture.get("status", {})

                home_team_name = teams.get("home", {}).get("name", "Home")
                away_team_name = teams.get("away", {}).get("name", "Away")
                home_logo = teams.get("home", {}).get("logo", "")
                away_logo = teams.get("away", {}).get("logo", "")

                matches.append({
                    "id": fixture.get("id"),
                    "home": home_team_name,
                    "home_team": home_team_name,
                    "home_logo": home_logo,
                    "away": away_team_name,
                    "away_team": away_team_name,
                    "away_logo": away_logo,
                    "home_score": goals.get("home", 0) if goals.get("home") is not None else 0,
                    "away_score": goals.get("away", 0) if goals.get("away") is not None else 0,
                    "status": status.get("short", "LIVE"),
                    "status_long": status.get("long", "In Play"),
                    "elapsed": status.get("elapsed", 0),
                    "competition": league.get("name", "Global Football"),
                    "league_name": league.get("name", "Global Football"),
                    "league_country": league.get("country", ""),
                    "date": fixture.get("date"),
                    "kickoff": fixture.get("date"),
                    "home_featured_player": get_player_portrait(home_team_name, home_logo),
                    "away_featured_player": get_player_portrait(away_team_name, away_logo)
                })
            return matches
    return []


async def get_live_sports_data() -> dict[str, Any]:
    """Retrieve live sports data from cache or provider with stale-data handling."""
    cache_key = "live_matches"
    now = time.monotonic()

    async with _cache_lock:
        cached = _live_cache.get(cache_key)
        if cached and (now - cached["timestamp"]) < CACHE_TTL["live"]:
            return {
                "success": True,
                "source": "API-Football Cache",
                "last_updated": cached["last_updated"],
                "is_stale": False,
                "matches": cached["data"]
            }

    try:
        fresh_matches = await fetch_live_matches_from_provider()
        iso_now = get_current_iso_timestamp()

        async with _cache_lock:
            _live_cache[cache_key] = {
                "timestamp": now,
                "last_updated": iso_now,
                "data": fresh_matches,
                "is_stale": False
            }

        return {
            "success": True,
            "source": "API-Football Live",
            "last_updated": iso_now,
            "is_stale": False,
            "matches": fresh_matches
        }
    except Exception as e:
        print("Live sports provider fetch error:", e)
        async with _cache_lock:
            cached = _live_cache.get(cache_key)
            if cached:
                return {
                    "success": True,
                    "source": "API-Football (Stale Fallback)",
                    "last_updated": cached["last_updated"],
                    "is_stale": True,
                    "matches": cached["data"]
                }

    return {
        "success": False,
        "source": "None",
        "last_updated": get_current_iso_timestamp(),
        "is_stale": True,
        "matches": []
    }
