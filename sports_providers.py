"""
CineSport Hub — Unified Free Sports Providers
=============================================

One-file FastAPI sports aggregator combining:
  * SportScore: multi-sport scores/fixtures (no key; attribution required)
  * API-Football: football (optional API key; free-tier quota applies)
  * football-data.org: football (optional token; limited free competitions)
  * OpenLigaDB: football results/fixtures (no key; strongest in Germany and
    community-supported competitions)
  * TheSportsDB: supplementary multi-sport event/team metadata (free V1 key)

Install:
    pip install fastapi uvicorn httpx

Optional environment variables:
    API_FOOTBALL_KEY=...
    FOOTBALL_DATA_TOKEN=...

Run standalone:
    uvicorn sports_providers:app --host 0.0.0.0 --port 8000

Integrate into your existing FastAPI backend:
    from sports_providers import router as sports_router
    app.include_router(sports_router)

This file provides sports DATA only. It does not provide video streams.
Free-provider coverage is not literally every league worldwide. It returns
competitions exposed by the providers and reports provider failures separately.

SportScore attribution is required when displaying its data:
    https://sportscore.com/
"""

from __future__ import annotations

import asyncio
import os
import time
from datetime import date, datetime, timezone
from typing import Any, Optional

import httpx
from fastapi import APIRouter, FastAPI, Query

router = APIRouter(prefix="/api/sports", tags=["Sports"])

SPORTSCORE_BASE = "https://sportscore.com/api/widget"
API_FOOTBALL_BASE = "https://v3.football.api-sports.io"
FOOTBALL_DATA_BASE = "https://api.football-data.org/v4"
OPENLIGADB_BASE = "https://api.openligadb.de"
THESPORTSDB_BASE = "https://www.thesportsdb.com/api/v1/json/123"

API_FOOTBALL_KEY = os.getenv("API_FOOTBALL_KEY", "").strip()
FOOTBALL_DATA_TOKEN = os.getenv("FOOTBALL_DATA_TOKEN", "").strip()

TIMEOUT = httpx.Timeout(15.0)
CACHE_TTL = 60
_cache: dict[str, tuple[float, Any]] = {}
_cache_lock = asyncio.Lock()

SUPPORTED_SPORTS = {"football", "basketball", "cricket", "tennis"}
SPORTSCORE_ATTRIBUTION = {
    "name": "SportScore",
    "url": "https://sportscore.com/",
    "required": True,
}

STARTER_COMPETITIONS = [
    {"name": "Premier League", "country": "England", "code": "PL"},
    {"name": "La Liga", "country": "Spain", "code": "PD"},
    {"name": "Serie A", "country": "Italy", "code": "SA"},
    {"name": "Bundesliga", "country": "Germany", "code": "BL1"},
    {"name": "Ligue 1", "country": "France", "code": "FL1"},
    {"name": "UEFA Champions League", "country": "Europe", "code": "CL"},
]


async def _get_json(
    client: httpx.AsyncClient,
    url: str,
    *,
    params: Optional[dict[str, Any]] = None,
    headers: Optional[dict[str, str]] = None,
) -> Any:
    response = await client.get(url, params=params, headers=headers)
    response.raise_for_status()
    return response.json()


async def _cached(key: str, loader, ttl: int = CACHE_TTL) -> Any:
    now = time.monotonic()
    async with _cache_lock:
        entry = _cache.get(key)
        if entry and now - entry[0] < ttl:
            return entry[1]

    result = await loader()
    async with _cache_lock:
        _cache[key] = (time.monotonic(), result)
    return result


def _items(payload: Any, *keys: str) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [x for x in payload if isinstance(x, dict)]
    if isinstance(payload, dict):
        for key in keys:
            value = payload.get(key)
            if isinstance(value, list):
                return [x for x in value if isinstance(x, dict)]
    return []


def _int_or_none(value: Any) -> Optional[int]:
    try:
        return int(value) if value is not None and value != "" else None
    except (ValueError, TypeError):
        return None


def _match(
    provider: str, sport: str, match_id: Any, league: Any, country: Any,
    home: Any, away: Any, home_score: Any = None, away_score: Any = None,
    status: Any = "UNKNOWN", start_time: Any = None,
) -> dict[str, Any]:
    return {
        "id": f"{provider}:{match_id}" if match_id is not None else None,
        "provider_id": str(match_id) if match_id is not None else None,
        "provider": provider,
        "sport": sport,
        "league": league,
        "country": country,
        "home_team": home,
        "away_team": away,
        "home_score": _int_or_none(home_score),
        "away_score": _int_or_none(away_score),
        "status": str(status or "UNKNOWN").upper(),
        "start_time": start_time,
    }


def _sportscore_match(item: dict[str, Any], sport: str) -> dict[str, Any]:
    home = item.get("home") or item.get("homeTeam") or item.get("home_team") or {}
    away = item.get("away") or item.get("awayTeam") or item.get("away_team") or {}
    league = item.get("league") or {}
    country = item.get("country") or {}

    if not isinstance(home, dict):
        home = {"name": home}
    if not isinstance(away, dict):
        away = {"name": away}
    if not isinstance(league, dict):
        league = {"name": league}

    return _match(
        "sportscore", sport,
        item.get("id") or item.get("match_id") or item.get("slug"),
        league.get("name") or item.get("league_name"),
        country.get("name") if isinstance(country, dict) else country,
        home.get("name") or home.get("title"),
        away.get("name") or away.get("title"),
        item.get("home_score", item.get("homeScore")),
        item.get("away_score", item.get("awayScore")),
        item.get("status") or item.get("state") or item.get("time_status"),
        item.get("start_time") or item.get("date") or item.get("datetime"),
    )


def _api_football_match(item: dict[str, Any]) -> dict[str, Any]:
    fixture = item.get("fixture") or {}
    teams = item.get("teams") or {}
    goals = item.get("goals") or {}
    league = item.get("league") or {}
    return _match(
        "api-football", "football", fixture.get("id"),
        league.get("name"), league.get("country"),
        (teams.get("home") or {}).get("name"),
        (teams.get("away") or {}).get("name"),
        goals.get("home"), goals.get("away"),
        (fixture.get("status") or {}).get("short"),
        fixture.get("date"),
    )


def _football_data_match(item: dict[str, Any]) -> dict[str, Any]:
    full_time = (item.get("score") or {}).get("fullTime") or {}
    return _match(
        "football-data", "football", item.get("id"),
        (item.get("competition") or {}).get("name"),
        (item.get("area") or {}).get("name"),
        (item.get("homeTeam") or {}).get("name"),
        (item.get("awayTeam") or {}).get("name"),
        full_time.get("home"), full_time.get("away"),
        item.get("status"), item.get("utcDate"),
    )


def _openligadb_match(item: dict[str, Any]) -> dict[str, Any]:
    results = item.get("matchResults") or []
    result = results[-1] if results else {}
    return _match(
        "openligadb", "football", item.get("matchID"),
        item.get("leagueName"), "Germany / community leagues",
        (item.get("team1") or {}).get("teamName"),
        (item.get("team2") or {}).get("teamName"),
        result.get("pointsTeam1"), result.get("pointsTeam2"),
        "FINISHED" if item.get("matchIsFinished") else "SCHEDULED",
        item.get("matchDateTimeUTC") or item.get("matchDateTime"),
    )


async def _sportscore(client: httpx.AsyncClient, sport: str, limit: int):
    data = await _get_json(
        client, f"{SPORTSCORE_BASE}/matches/",
        params={"sport": sport, "limit": min(max(limit, 1), 50)},
        headers={"User-Agent": "CineSportHub/1.0"},
    )
    return [_sportscore_match(x, sport) for x in _items(data, "matches", "data", "results")]


async def _api_football(client: httpx.AsyncClient, day: date):
    if not API_FOOTBALL_KEY:
        return []
    data = await _get_json(
        client, f"{API_FOOTBALL_BASE}/fixtures",
        params={"date": day.isoformat(), "timezone": "UTC"},
        headers={"x-apisports-key": API_FOOTBALL_KEY},
    )
    return [_api_football_match(x) for x in _items(data, "response")]


async def _football_data(client: httpx.AsyncClient, day: date):
    if not FOOTBALL_DATA_TOKEN:
        return []
    data = await _get_json(
        client, f"{FOOTBALL_DATA_BASE}/matches",
        params={"dateFrom": day.isoformat(), "dateTo": day.isoformat()},
        headers={"X-Auth-Token": FOOTBALL_DATA_TOKEN},
    )
    return [_football_data_match(x) for x in _items(data, "matches")]


async def _openligadb(client: httpx.AsyncClient, season: int):
    leagues_data = await _get_json(client, f"{OPENLIGADB_BASE}/getavailableleagues/{season}")
    shortcuts = list(dict.fromkeys(
        x.get("leagueShortcut") for x in _items(leagues_data)
        if x.get("leagueShortcut")
    ))[:12]

    async def fetch_league(shortcut: str):
        try:
            data = await _get_json(
                client, f"{OPENLIGADB_BASE}/getmatchdata/{shortcut}/{season}"
            )
            return [_openligadb_match(x) for x in _items(data)]
        except (httpx.HTTPError, ValueError):
            return []

    groups = await asyncio.gather(*(fetch_league(x) for x in shortcuts))
    return [match for group in groups for match in group]


async def _thesportsdb(client: httpx.AsyncClient, day: date, sport_name: str):
    data = await _get_json(
        client, f"{THESPORTSDB_BASE}/eventsday.php",
        params={"d": day.isoformat(), "s": sport_name},
    )
    output = []
    for item in _items(data, "events"):
        output.append(_match(
            "thesportsdb", sport_name.lower(), item.get("idEvent"),
            item.get("strLeague"), item.get("strCountry"),
            item.get("strHomeTeam"), item.get("strAwayTeam"),
            item.get("intHomeScore"), item.get("intAwayScore"),
            item.get("strStatus") or "SCHEDULED",
            item.get("strTimestamp") or item.get("dateEvent"),
        ))
    return output


async def _safe_provider(name: str, request):
    try:
        matches = await request
        return name, matches, None
    except Exception as exc:
        return name, [], type(exc).__name__


def _deduplicate(matches: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen = set()
    result = []
    for item in matches:
        key = (
            str(item.get("sport") or "").lower(),
            str(item.get("home_team") or "").strip().lower(),
            str(item.get("away_team") or "").strip().lower(),
            str(item.get("start_time") or "")[:10],
            str(item.get("league") or "").strip().lower(),
        )
        if not key[1] or not key[2]:
            key = (item.get("provider"), item.get("id"))
        if key not in seen:
            seen.add(key)
            result.append(item)
    return result


async def aggregate_matches(
    sport: str = "football",
    match_date: Optional[date] = None,
    limit: int = 50,
) -> dict[str, Any]:
    sport = sport.lower()
    if sport not in SUPPORTED_SPORTS:
        return {
            "sport": sport, "count": 0, "matches": [],
            "error": f"Unsupported sport. Choose from {sorted(SUPPORTED_SPORTS)}",
        }

    day = match_date or datetime.now(timezone.utc).date()
    cache_key = f"all:{sport}:{day.isoformat()}:{limit}"

    async def load():
        async with httpx.AsyncClient(timeout=TIMEOUT, follow_redirects=True) as client:
            jobs = [_safe_provider("sportscore", _sportscore(client, sport, limit))]

            if sport == "football":
                jobs.extend([
                    _safe_provider("api-football", _api_football(client, day)),
                    _safe_provider("football-data", _football_data(client, day)),
                    _safe_provider("openligadb", _openligadb(client, day.year)),
                    _safe_provider("thesportsdb", _thesportsdb(client, day, "Soccer")),
                ])
            else:
                display_name = {
                    "basketball": "Basketball",
                    "cricket": "Cricket",
                    "tennis": "Tennis",
                }[sport]
                jobs.append(_safe_provider(
                    "thesportsdb", _thesportsdb(client, day, display_name)
                ))

            provider_results = await asyncio.gather(*jobs)

        combined = []
        providers = {}
        for name, matches, error in provider_results:
            providers[name] = {
                "ok": error is None,
                "count": len(matches),
                "error": error,
            }
            combined.extend(matches)

        combined = _deduplicate(combined)
        combined.sort(key=lambda x: str(x.get("start_time") or ""))
        return {
            "sport": sport,
            "date": day.isoformat(),
            "count": len(combined),
            "matches": combined[:limit * 5],
            "providers": providers,
            "attribution": [SPORTSCORE_ATTRIBUTION],
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }

    return await _cached(cache_key, load)


@router.get("/matches")
async def get_matches(
    sport: str = Query("football"),
    match_date: date = Query(default_factory=lambda: datetime.now(timezone.utc).date(), alias="date"),
    limit: int = Query(50, ge=1, le=100),
):
    """Combined fixtures/results for a requested sport and date."""
    return await aggregate_matches(sport, match_date, limit)


@router.get("/live")
async def get_live(
    sport: str = Query("football"),
    limit: int = Query(50, ge=1, le=100),
):
    """Filter aggregated matches to statuses commonly used for live play."""
    data = await aggregate_matches(sport, None, limit)
    live_statuses = {
        "LIVE", "IN_PLAY", "1H", "2H", "HT", "ET", "P",
        "Q1", "Q2", "Q3", "Q4", "INPROGRESS",
    }
    matches = [
        x for x in data.get("matches", [])
        if str(x.get("status", "")).upper() in live_statuses
    ]
    return {**data, "matches": matches, "count": len(matches)}


@router.get("/providers")
async def providers():
    """Provider availability and configuration; never returns secret values."""
    return {
        "providers": [
            {
                "name": "SportScore", "enabled": True, "key_required": False,
                "authorization_required": True,
                "sports": ["football", "basketball", "cricket", "tennis"],
            },
            {
                "name": "API-Football", "enabled": bool(API_FOOTBALL_KEY),
                "key_required": True, "sports": ["football"],
            },
            {
                "name": "football-data.org", "enabled": bool(FOOTBALL_DATA_TOKEN),
                "key_required": True, "sports": ["football"],
            },
            {
                "name": "OpenLigaDB", "enabled": True, "key_required": False,
                "sports": ["football"],
            },
            {
                "name": "TheSportsDB", "enabled": True, "key_required": False,
                "sports": ["multi-sport events and metadata"],
            },
        ],
        "limitations": [
            "Free-tier quotas and league coverage vary.",
            "No free provider guarantees every competition worldwide.",
            "These services provide sports data, not streaming video rights.",
        ],
    }


@router.get("/leagues")
async def leagues():
    """Discover competitions exposed by football-data.org and OpenLigaDB."""
    async with httpx.AsyncClient(timeout=TIMEOUT, follow_redirects=True) as client:
        jobs = []
        if FOOTBALL_DATA_TOKEN:
            jobs.append(_safe_provider(
                "football-data",
                _get_json(
                    client, f"{FOOTBALL_DATA_BASE}/competitions",
                    headers={"X-Auth-Token": FOOTBALL_DATA_TOKEN},
                ),
            ))
        jobs.append(_safe_provider(
            "openligadb",
            _get_json(client, f"{OPENLIGADB_BASE}/getavailableleagues"),
        ))
        results = await asyncio.gather(*jobs)

    discovered = []
    status = {}
    for name, payload, error in results:
        status[name] = {"ok": error is None, "error": error}
        if error:
            continue
        if name == "football-data":
            for item in _items(payload, "competitions"):
                discovered.append({
                    "name": item.get("name"),
                    "country": (item.get("area") or {}).get("name"),
                    "code": item.get("code"),
                    "provider": name,
                })
            },
        elif name == "openligadb":
            for item in _items(payload):
                discovered.append({
                    "name": item.get("leagueName"),
                    "country": "Germany / community leagues",
                    "code": item.get("leagueShortcut"),
                    "provider": name,
                })

    return {
        "starter_competitions": STARTER_COMPETITIONS,
        "discovered_competitions": discovered,
        "providers": streamUltrasHQ if hasattr(globals(), 'streamUltrasHQ') else "active",
        "note": "This is the set exposed by the configured free providers, not a complete worldwide league registry.",
    }


# Standalone app for testing.
app = FastAPI(title="CineSport Hub Sports Aggregator", version="1.0.0")
app.include_router(router)


@app.get("/")
async def root():
    return {
        "service": "CineSport Hub Sports Aggregator",
        "docs": "/docs",
        "matches": "/api/sports/matches?sport=football",
        "providers": "/api/sports/providers",
    }
