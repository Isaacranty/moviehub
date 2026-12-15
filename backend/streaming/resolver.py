import asyncio
from typing import List, Dict, Any
from streaming.providers.jellyfin import get_jellyfin_sources
from streaming.providers.internet_archive import get_internet_archive_sources
from streaming.providers.external import get_external_sources

async def resolve_movie_sources(movie_id: str, title: str) -> List[Dict[str, Any]]:
    # Gather sources from all providers concurrently
    jellyfin_task = get_jellyfin_sources(movie_id, title)
    ia_task = get_internet_archive_sources(movie_id, title)
    external_task = get_external_sources(movie_id, title)

    results = await asyncio.gather(jellyfin_task, ia_task, external_task, return_exceptions=True)

    sources = []
    for res in results:
        if isinstance(res, list):
            sources.extend(res)

    return sources
