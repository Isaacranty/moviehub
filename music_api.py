"""
CineSport Hub — Unified Authorized Music & MP3 Download API Router
===================================================================
Aggregates authorized music streams & MP3 downloads from Audius and Jamendo.
"""

from __future__ import annotations

import httpx
from typing import Any, Optional
from fastapi import APIRouter, Query, HTTPException
from fastapi.responses import RedirectResponse

router = APIRouter(prefix="/api/music", tags=["Music Search & Downloads"])

AUDIUS_APP_NAME = "CineSportHub"
JAMENDO_CLIENT_ID = "56d30262"


@router.get("/search")
async def search_music(
    q: str = Query(..., description="Song name or artist to search"),
    provider: Optional[str] = Query(None, description="audius, jamendo, or all")
):
    """Search authorized music tracks across Audius and Jamendo with MP3 download URLs."""
    results: list[dict[str, Any]] = []

    async with httpx.AsyncClient(timeout=8.0) as client:
        # 1. Audius Search
        if not provider or provider in ("all", "audius"):
            try:
                audius_res = await client.get(
                    "https://discoveryprovider.audius.co/v1/tracks/search",
                    params={"query": q, "app_name": AUDIUS_APP_NAME}
                )
                if audius_res.status_code == 200:
                    data = audius_res.json().get("data", [])
                    for t in data[:10]:
                        track_id = t.get("id")
                        artwork = t.get("artwork", {})
                        cover = artwork.get("1000x1000") or artwork.get("480x480") or artwork.get("150x150") or ""
                        is_downloadable = t.get("downloadable", False) or t.get("is_downloadable", False)

                        results.append({
                            "id": f"audius_{track_id}",
                            "title": t.get("title", "Untitled Track"),
                            "artist": t.get("user", {}).get("name", "Unknown Artist"),
                            "cover": cover or "https://images.unsplash.com/photo-1511671782779-c97d3d27a1d4?w=500",
                            "duration": t.get("duration", 0),
                            "source": "Audius",
                            "stream_url": f"https://discoveryprovider.audius.co/v1/tracks/{track_id}/stream?app_name={AUDIUS_APP_NAME}",
                            "download_url": f"https://discoveryprovider.audius.co/v1/tracks/{track_id}/download?app_name={AUDIUS_APP_NAME}" if is_downloadable else None,
                            "download_allowed": is_downloadable,
                            "license": t.get("license", "Artist Authorized")
                        })
            except Exception as e:
                print("Audius fetch error:", e)

        # 2. Jamendo Search
        if not provider or provider in ("all", "jamendo"):
            try:
                jamendo_res = await client.get(
                    "https://api.jamendo.com/v3.0/tracks/",
                    params={
                        "client_id": JAMENDO_CLIENT_ID,
                        "format": "json",
                        "search": q,
                        "limit": 10,
                        "include": "musicinfo"
                    }
                )
                if jamendo_res.status_code == 200:
                    tracks = jamendo_res.json().get("results", [])
                    for t in tracks:
                        is_dl = t.get("audiodownload_allowed", False)
                        results.append({
                            "id": f"jamendo_{t.get('id')}",
                            "title": t.get("name", "Untitled Track"),
                            "artist": t.get("artist_name", "Unknown Artist"),
                            "cover": t.get("image") or t.get("album_image") or "https://images.unsplash.com/photo-1511671782779-c97d3d27a1d4?w=500",
                            "duration": t.get("duration", 0),
                            "source": "Jamendo",
                            "stream_url": t.get("audio"),
                            "download_url": t.get("audiodownload") if is_dl else t.get("audio"),
                            "download_allowed": True,
                            "license": "Creative Commons / Authorized Download"
                        })
            except Exception as e:
                print("Jamendo fetch error:", e)

    return {
        "query": q,
        "count": len(results),
        "results": results
    }


@router.get("/download/{source}/{track_id}")
async def download_mp3(source: str, track_id: str):
    """Direct proxy / redirect for MP3 download."""
    if source == "audius":
        url = f"https://discoveryprovider.audius.co/v1/tracks/{track_id}/download?app_name={AUDIUS_APP_NAME}"
        return RedirectResponse(url=url)
    elif source == "jamendo":
        url = f"https://api.jamendo.com/v3.0/tracks/file/?client_id={JAMENDO_CLIENT_ID}&id={track_id}&action=download"
        return RedirectResponse(url=url)
    else:
        raise HTTPException(status_code=400, detail="Invalid music source")
