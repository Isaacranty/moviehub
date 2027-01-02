"""
CineSport Hub — Curated Football IPTV & Broadcast Channels Catalog
==================================================================
Provides verified football channels with smart team-matching metadata.
"""

from __future__ import annotations
from typing import Any, Optional

FOOTBALL_IPTV_CHANNELS: list[dict[str, Any]] = [
    {
        "id": "sky_pl",
        "name": "Sky Sports Premier League HD",
        "url": "https://cdn.stmify.com/out/v1/SKY_SPORTS_PREMIER_LEAGUE/index.m3u8",
        "group": "Sky Sports",
        "teams": ["arsenal", "chelsea", "liverpool", "manchester city", "manchester united", "tottenham", "newcastle", "aston villa"],
        "competition": "Premier League",
        "quality": "1080p"
    },
    {
        "id": "sky_football",
        "name": "Sky Sports Football HD",
        "url": "https://zzytv.ddns.net/stream/Sky-Sports-Football-HD.ts",
        "group": "Sky Sports",
        "teams": ["championship", "celtic", "rangers", "efl"],
        "competition": "EFL Championship",
        "quality": "1080p"
    },
    {
        "id": "tnt_sports_1",
        "name": "TNT Sports 1 UK HD",
        "url": "https://bban-b.iccdn.stream/v1/master/5d09f7a8c3e8093d9a0d8e8b/tnt-sports-1/index.m3u8",
        "group": "TNT Sports",
        "teams": ["champions league", "arsenal", "chelsea", "real madrid", "bayern munich"],
        "competition": "UEFA Champions League",
        "quality": "1080p"
    },
    {
        "id": "bein_1",
        "name": "beIN SPORTS 1 HD",
        "url": "http://27.124.71.27/beIN_Sports_1/index.m3u8",
        "group": "beIN SPORTS",
        "teams": ["paris saint germain", "barcelona", "real madrid", "atletico madrid", "psg"],
        "competition": "La Liga",
        "quality": "1080p"
    },
    {
        "id": "bein_2",
        "name": "beIN SPORTS 2 HD",
        "url": "http://27.124.71.27/beIN_Sports_2/index.m3u8",
        "group": "beIN SPORTS",
        "teams": ["juventus", "ac milan", "inter milan", "napoli", "roma"],
        "competition": "Serie A",
        "quality": "1080p"
    },
    {
        "id": "espn_us",
        "name": "ESPN United States HD",
        "url": "http://85.237.89.160:9590/usa-s/ESPN-HD/index.m3u8",
        "group": "ESPN",
        "teams": ["mls", "concacaf", "inter miami", "la galaxy"],
        "competition": "MLS",
        "quality": "720p"
    },
    {
        "id": "cbs_golazo",
        "name": "CBS Sports Golazo Network",
        "url": "https://dai.google.com/linear/hls/event/7f3Wv6f7QEKfQna22jHqLQ/master.m3u8",
        "group": "CBS Sports",
        "teams": ["champions league", "serie a", "concacaf"],
        "competition": "UEFA Champions League",
        "quality": "1080p"
    },
    {
        "id": "fifa_plus",
        "name": "FIFA+ English",
        "url": "https://95cedebd.wurl.com/master/f36d25e7e52f1ba8d7e56eb859c636563214f541/Vml6aW9fRklGQVBsdXNFbmdsaXNoX0hMUw/playlist.m3u8",
        "group": "FIFA+",
        "teams": ["international", "world cup", "fufa", "uganda"],
        "competition": "International",
        "quality": "1080p"
    },
    {
        "id": "nbs_sport",
        "name": "NBS Sport Uganda",
        "url": "https://live.nextmedia.ug/hls/nbstv.m3u8",
        "group": "Uganda Sports",
        "teams": ["uganda", "vipers", "kcca", "express", "sc villa", "uganda premier league"],
        "competition": "Uganda Premier League",
        "quality": "1080p"
    }
]


def get_football_channels() -> list[dict[str, Any]]:
    return FOOTBALL_IPTV_CHANNELS


def rank_channels_for_match(home_team: str, away_team: str, competition: str) -> list[dict[str, Any]]:
    """Smart chemistry ranking algorithm to find the best matching channels for a fixture."""
    norm_home = (home_team or "").lower().strip()
    norm_away = (away_team or "").lower().strip()
    norm_comp = (competition or "").lower().strip()

    ranked = []
    for ch in FOOTBALL_IPTV_CHANNELS:
        score = 0
        ch_teams = [t.lower() for t in ch.get("teams", [])]
        ch_comp = (ch.get("competition") or "").lower()
        ch_name = ch.get("name", "").lower()

        # Team name match
        if any(t in norm_home or norm_home in t for t in ch_teams) or any(t in norm_away or norm_away in t for t in ch_teams):
            score += 50

        # Competition match
        if norm_comp and (norm_comp in ch_comp or ch_comp in norm_comp or norm_comp in ch_name):
            score += 30

        # Quality bonus
        if ch.get("quality") == "1080p":
            score += 10

        ranked.append({
            **ch,
            "match_score": score,
            "confirmed": score >= 50
        })

    ranked.sort(key=lambda x: x["match_score"], reverse=True)
    return ranked
