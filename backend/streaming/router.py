from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from database import get_db
from models import WatchHistory, User
from auth import get_current_user
from streaming.models import MovieStreamResponse, StreamSource
from streaming.resolver import resolve_movie_sources
from health import verify_source_health

router = APIRouter(prefix="/api/stream", tags=["Streaming & Sources"])

@router.get("/sources/{movie_id}", response_model=MovieStreamResponse)
async def get_movie_sources(movie_id: str, title: Optional[str] = "Featured Movie"):
    raw_sources = await resolve_movie_sources(movie_id, title)

    verified_sources = []
    for src in raw_sources:
        is_healthy = await verify_source_health(src["url"])
        verified_sources.append(StreamSource(
            provider=src["provider"],
            type=src["type"],
            url=src["url"],
            quality=src["quality"],
            available=is_healthy
        ))

    return MovieStreamResponse(
        movie_id=movie_id,
        title=title,
        sources=verified_sources,
        subtitles=[
            {"language": "English", "url": "https://example.com/sub_en.vtt"},
            {"language": "Spanish", "url": "https://example.com/sub_es.vtt"}
        ]
    )

@router.get("/health")
async def check_streaming_health():
    return {"status": "online", "providers": ["jellyfin", "internet_archive", "external"]}
