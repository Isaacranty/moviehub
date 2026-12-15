import httpx
import logging

logger = logging.getLogger(__name__)

async def get_internet_archive_sources(movie_id: str, title: str):
    sources = []
    try:
        clean_title = title.replace(":", " ").strip()
        async with httpx.AsyncClient(timeout=6.0, follow_redirects=True) as client:
            res = await client.get(
                "https://archive.org/advancedsearch.php",
                params={
                    "q": f"title:({clean_title}) AND mediatype:(movies)",
                    "fl[]": "identifier,title,filecount",
                    "rows": 1,
                    "output": "json"
                }
            )
            if res.status_code == 200:
                docs = res.json().get("response", {}).get("docs", [])
                if docs:
                    identifier = docs[0].get("identifier")
                    mp4_url = f"https://archive.org/download/{identifier}/{identifier}.mp4"
                    sources.append({
                        "provider": "internet_archive",
                        "type": "mp4",
                        "url": mp4_url,
                        "quality": "720p",
                        "available": True
                    })
    except Exception as exc:
        logger.warning(f"Internet Archive provider error: {exc}")

    return sources
