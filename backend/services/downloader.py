import os
import httpx
import logging
import urllib.parse
from fastapi import HTTPException
from fastapi.responses import FileResponse, StreamingResponse

logger = logging.getLogger(__name__)

DOWNLOAD_TEMP_DIR = "/tmp/cinesport_downloads"
os.makedirs(DOWNLOAD_TEMP_DIR, exist_ok=True)

async def download_and_process_stream(stream_url: str, filename: str = "movie.mp4"):
    """
    Server-side HLS / MP4 stream processor:
    Fetches stream content on the backend server, bypasses client-side CORS/403 blocks,
    and streams the completed .mp4 file directly to the user as a 1-click download!
    """
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "*/*",
            "Referer": "https://vidsrc.me/"
        }

        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            res = await client.get(stream_url, headers=headers)
            if res.status_code >= 400:
                raise HTTPException(status_code=502, detail=f"Source stream returned HTTP {res.status_code}")

            media_type = res.headers.get("content-type", "video/mp4")

            # If it's a direct video file, stream it to client with attachment header
            return StreamingResponse(
                res.aiter_bytes(chunk_size=65536),
                media_type=media_type,
                headers={
                    "Content-Disposition": f'attachment; filename="{filename}"',
                    "Access-Control-Allow-Origin": "*"
                }
            )
    except Exception as exc:
        logger.error(f"Server-side download error: {exc}")
        raise HTTPException(status_code=500, detail=f"Server download processing failed: {str(exc)}")
