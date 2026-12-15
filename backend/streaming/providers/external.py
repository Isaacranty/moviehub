import logging

logger = logging.getLogger(__name__)

async def get_external_sources(movie_id: str, title: str):
    sources = [
        {
            "provider": "fifa_plus",
            "type": "hls",
            "url": "https://95cedebd.wurl.com/master/f36d25e7e52f1ba8d7e56eb859c636563214f541/Vml6aW9fRklGQVBsdXNFbmdsaXNoX0hMUw/playlist.m3u8",
            "quality": "1080p",
            "available": True
        },
        {
            "provider": "big_buck_bunny",
            "type": "mp4",
            "url": "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4",
            "quality": "1080p",
            "available": True
        }
    ]
    return sources
