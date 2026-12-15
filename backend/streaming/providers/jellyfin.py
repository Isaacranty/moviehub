import os
import httpx
import logging

logger = logging.getLogger(__name__)

JELLYFIN_URL = os.getenv("JELLYFIN_URL", "")
JELLYFIN_API_KEY = os.getenv("JELLYFIN_API_KEY", "")

async def get_jellyfin_sources(movie_id: str, title: str):
    sources = []
    if not JELLYFIN_URL or not JELLYFIN_API_KEY:
        return sources

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            # Search Jellyfin library
            search_res = await client.get(
                f"{JELLYFIN_URL.rstrip('/')}/Items",
                headers={"X-Emby-Token": JELLYFIN_API_KEY},
                params={"searchTerm": title, "IncludeItemTypes": "Movie,Series", "Recursive": "true"}
            )
            if search_res.status_code == 200:
                items = search_res.json().get("Items", [])
                if items:
                    item_id = items[0].get("Id")
                    # Generate HLS stream URL for Jellyfin item
                    hls_url = f"{JELLYFIN_URL.rstrip('/')}/Videos/{item_id}/master.m3u8?api_key={JELLYFIN_API_KEY}"
                    sources.append({
                        "provider": "jellyfin",
                        "type": "hls",
                        "url": hls_url,
                        "quality": "1080p",
                        "available": True
                    })
    except Exception as exc:
        logger.warning(f"Jellyfin provider error: {exc}")

    return sources
