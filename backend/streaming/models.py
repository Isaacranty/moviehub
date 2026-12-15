from pydantic import BaseModel
from typing import List, Optional

class StreamSource(BaseModel):
    provider: str
    type: str # hls, mp4, embed
    url: str
    quality: str # 1080p, 720p, 480p, 4K
    available: bool

class MovieStreamResponse(BaseModel):
    movie_id: str
    title: str
    sources: List[StreamSource]
    subtitles: Optional[List[dict]] = []
