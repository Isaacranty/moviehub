import httpx
import logging

logger = logging.getLogger(__name__)

async def verify_source_health(url: str) -> bool:
    try:
        async with httpx.AsyncClient(timeout=4.0, follow_redirects=True) as client:
            res = await client.head(url)
            if res.status_code < 400:
                return True
            # Fallback to GET stream check
            res_get = await client.get(url, headers={"Range": "bytes=0-512"})
            return res_get.status_code < 400
    except Exception:
        return False
