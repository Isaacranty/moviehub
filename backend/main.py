import sys
import os
import urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import httpx
from pydantic import BaseModel
from fastapi import FastAPI, Depends, HTTPException, status, Request, Response
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timedelta, timezone

from database import engine, Base, get_db
from models import User, Profile, Favourite, WatchHistory, Review, Announcement, MatchFixture, Feedback, VisitorLog
from schemas import (
    UserCreate, UserLogin, Token, ProfileCreate, ProfileResponse,
    FavouriteCreate, FavouriteResponse, WatchHistoryUpdate, WatchHistoryResponse,
    ReviewCreate, ReviewResponse, AnnouncementCreate, AnnouncementResponse
)
from auth import (
    get_password_hash, verify_password, create_access_token,
    get_current_user, get_current_admin
)
from streaming.router import router as streaming_router
from music_api import router as music_router
from sports.router import router as sports_api_router
from sports_providers import router as sports_providers_router
from csh_websockets import ws_manager, WebSocketDisconnect, WebSocket

Base.metadata.create_all(bind=engine)

app = FastAPI(title="CineSport Hub Backend", version="1.0.0")
app.include_router(streaming_router)
app.include_router(music_router)
app.include_router(sports_api_router)
app.include_router(sports_providers_router)

@app.websocket("/ws/live-scores")
async def websocket_live_scores(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            await websocket.send_text(f"PONG: {data}")
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def add_cors_headers(request: Request, call_next):
    if request.method == "OPTIONS":
        return Response(
            status_code=200,
            headers={
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
                "Access-Control-Allow-Headers": "*",
            }
        )
    response = await call_next(request)
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "*"
    return response

TMDB_API_KEY = os.getenv("TMDB_API_KEY", "0b534706b58a942991f39348489b67e7")

# --- AUTHENTICATION ---
@app.post("/api/auth/register", response_model=Token)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == user_data.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    hashed_pw = get_password_hash(user_data.password)
    is_first = db.query(User).count() == 0

    new_user = User(email=user_data.email, hashed_password=hashed_pw, is_admin=is_first)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    default_profile = Profile(user_id=new_user.id, name="Default Profile")
    db.add(default_profile)
    db.commit()

    access_token = create_access_token(data={"sub": new_user.email})
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/api/auth/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Incorrect email or password")

    access_token = create_access_token(data={"sub": user.email})
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/api/auth/me")
def read_users_me(current_user: User = Depends(get_current_user)):
    return {"email": current_user.email, "is_admin": current_user.is_admin, "id": current_user.id}

class GoogleAuthRequest(BaseModel):
    email: str
    google_token: str

@app.post("/api/auth/google", response_model=Token)
async def google_auth(auth_data: GoogleAuthRequest, db: Session = Depends(get_db)):
    email_to_use = auth_data.email
    async with httpx.AsyncClient(timeout=8.0) as client:
        try:
            g_res = await client.get(f"https://oauth2.googleapis.com/tokeninfo?id_token={auth_data.google_token}")
            if g_res.status_code == 200:
                g_info = g_res.json()
                verified_email = g_info.get("email")
                if verified_email and verified_email == auth_data.email:
                    email_to_use = verified_email
                else:
                    raise HTTPException(status_code=400, detail="Google token email mismatch")
        except HTTPException as he:
            raise he
        except Exception:
            pass

    user = db.query(User).filter(User.email == email_to_use).first()
    if not user:
        hashed_pw = get_password_hash(os.urandom(16).hex())
        is_first = db.query(User).count() == 0
        user = User(email=email_to_use, hashed_password=hashed_pw, is_admin=is_first)
        db.add(user)
        db.commit()
        db.refresh(user)

        default_profile = Profile(user_id=user.id, name="Google Profile")
        db.add(default_profile)
        db.commit()

    access_token = create_access_token(data={"sub": user.email})
    return {"access_token": access_token, "token_type": "bearer"}

# --- PROFILES ---
@app.get("/api/profiles", response_model=List[ProfileResponse])
def get_profiles(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Profile).filter(Profile.user_id == current_user.id).all()

@app.post("/api/profiles", response_model=ProfileResponse)
def create_profile(profile_data: ProfileCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    new_profile = Profile(user_id=current_user.id, name=profile_data.name, avatar_url=profile_data.avatar_url or "https://image.tmdb.org/t/p/w200/default_avatar.png")
    db.add(new_profile)
    db.commit()
    db.refresh(new_profile)
    return new_profile

# --- WATCHLIST (FAVOURITES) ---
@app.get("/api/watchlist/{profile_id}", response_model=List[FavouriteResponse])
def get_watchlist(profile_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(Profile).filter(Profile.id == profile_id, Profile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return db.query(Favourite).filter(Favourite.profile_id == profile_id).all()

@app.post("/api/watchlist/{profile_id}", response_model=FavouriteResponse)
def add_to_watchlist(profile_id: int, fav: FavouriteCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(Profile).filter(Profile.id == profile_id, Profile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    existing = db.query(Favourite).filter(Favourite.profile_id == profile_id, Favourite.title_id == fav.title_id).first()
    if existing:
        return existing

    new_fav = Favourite(profile_id=profile_id, **fav.dict())
    db.add(new_fav)
    db.commit()
    db.refresh(new_fav)
    return new_fav

@app.delete("/api/watchlist/{profile_id}/{title_id}")
def remove_from_watchlist(profile_id: int, title_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(Profile).filter(Profile.id == profile_id, Profile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    fav = db.query(Favourite).filter(Favourite.profile_id == profile_id, Favourite.title_id == title_id).first()
    if fav:
        db.delete(fav)
        db.commit()
    return {"status": "success"}

# --- CONTINUE WATCHING HISTORY ---
@app.get("/api/history/{profile_id}", response_model=List[WatchHistoryResponse])
def get_history(profile_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(Profile).filter(Profile.id == profile_id, Profile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return db.query(WatchHistory).filter(WatchHistory.profile_id == profile_id).order_by(WatchHistory.updated_at.desc()).all()

@app.post("/api/history/{profile_id}", response_model=WatchHistoryResponse)
def update_history(profile_id: int, hist: WatchHistoryUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(Profile).filter(Profile.id == profile_id, Profile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    history_item = db.query(WatchHistory).filter(WatchHistory.profile_id == profile_id, WatchHistory.title_id == hist.title_id).first()
    if history_item:
        history_item.season = hist.season
        history_item.episode = hist.episode
        history_item.progress_seconds = hist.progress_seconds
        history_item.duration_seconds = hist.duration_seconds
        history_item.updated_at = datetime.utcnow()
    else:
        history_item = WatchHistory(profile_id=profile_id, **hist.dict())
        db.add(history_item)

    db.commit()
    db.refresh(history_item)
    return history_item

@app.delete("/api/history/{profile_id}/{title_id}")
def remove_history(profile_id: int, title_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(Profile).filter(Profile.id == profile_id, Profile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    item = db.query(WatchHistory).filter(WatchHistory.profile_id == profile_id, WatchHistory.title_id == title_id).first()
    if item:
        db.delete(item)
        db.commit()
    return {"status": "success"}

# --- REVIEWS & COMMUNITY ---
@app.get("/api/reviews/{title_id}", response_model=List[ReviewResponse])
def get_reviews(title_id: str, db: Session = Depends(get_db)):
    return db.query(Review).filter(Review.title_id == title_id).order_by(Review.created_at.desc()).all()

@app.post("/api/reviews", response_model=ReviewResponse)
def create_review(review_data: ReviewCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    new_review = Review(user_id=current_user.id, **review_data.dict())
    db.add(new_review)
    db.commit()
    db.refresh(new_review)
    return new_review

# --- TMDB SECURE PROXY ---
@app.get("/api/proxy/tmdb/{path:path}")
async def tmdb_proxy(path: str, request: Request):
    try:
        params = dict(request.query_params)
        params["api_key"] = TMDB_API_KEY
        async with httpx.AsyncClient(timeout=10.0) as client:
            url = f"https://api.themoviedb.org/3/{path}"
            response = await client.get(url, params=params)
            if response.status_code == 404:
                raise HTTPException(status_code=404, detail="TMDB resource not found")
            if not response.is_success:
                raise HTTPException(status_code=response.status_code, detail=f"TMDB API Error: {response.text}")
            return response.json()
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"TMDB Proxy connection error: {str(e)}")

import ipaddress

BLOCKED_IP_NETWORKS = [
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("169.254.0.0/16"),
]

def is_ssrf_safe_url(target_url: str) -> bool:
    try:
        parsed = urllib.parse.urlparse(target_url)
        if parsed.scheme not in ("http", "https"):
            return False
        hostname = parsed.hostname
        if not hostname or hostname in ("localhost", "127.0.0.1", "0.0.0.0"):
            return False
        try:
            ip = ipaddress.ip_address(hostname)
            for net in BLOCKED_IP_NETWORKS:
                if ip in net:
                    return False
        except ValueError:
            pass
        return True
    except Exception:
        return False

# --- STREAM CORS PROXY ---
@app.get("/api/proxy/stream")
async def stream_proxy(url: str, request: Request):
    if not is_ssrf_safe_url(url):
        raise HTTPException(status_code=400, detail="Invalid or restricted stream URL")
    try:
        # Prevent recursive proxy loop nesting
        while "/api/proxy/stream?url=" in url or "/api/proxy/stream?url%3D" in url or "cinesport-backend.onrender.com" in url:
            if "url=" in url:
                url = urllib.parse.unquote(url.split("url=")[-1])
            else:
                break

        parsed_base = urllib.parse.urlparse(url)
        base_prefix = f"{parsed_base.scheme}://{parsed_base.netloc}"
        path_dir = os.path.dirname(parsed_base.path)
        if path_dir == "/":
            path_dir = ""

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "*/*",
            "Accept-Language": "en-US,en;q=0.9"
        }
        if "brightcove" in url or "fastly" in url:
            headers["Referer"] = "https://www.manutd.com/"
            headers["Origin"] = "https://www.manutd.com"
        elif "amagi.tv" in url:
            headers["Referer"] = "https://www.rakuten.tv/"
            headers["Origin"] = "https://www.rakuten.tv"
        elif "trace.plus" in url or "channels.trace.plus" in url:
            headers["Referer"] = "https://trace.plus/"
            headers["Origin"] = "https://trace.plus"
        else:
            headers["Referer"] = f"{base_prefix}/"
            headers["Origin"] = base_prefix

        timeout_config = httpx.Timeout(10.0, connect=5.0)
        async with httpx.AsyncClient(timeout=timeout_config, follow_redirects=True) as client:
            try:
                res = await client.get(url, headers=headers)
            except Exception as net_err:
                return Response(
                    content=f"#EXTM3U\n#EXT-X-ERROR: Connection timed out ({str(net_err)})",
                    status_code=502,
                    headers={
                        "Access-Control-Allow-Origin": "*",
                        "Content-Type": "application/vnd.apple.mpegurl"
                    }
                )

            content_type = res.headers.get("content-type", "application/vnd.apple.mpegurl")
            content = res.content

            # If it's an m3u8 playlist, read and rewrite relative URLs
            if ".m3u" in url or "m3u" in content_type or b"#EXTM3U" in content:
                backend_base = str(request.base_url).rstrip("/")

                lines = content.decode("utf-8", errors="ignore").splitlines()
                new_lines = []
                for line in lines:
                    line_str = line.strip()
                    if line_str and not line_str.startswith("#"):
                        if not line_str.startswith("http://") and not line_str.startswith("https://"):
                            if line_str.startswith("/"):
                                absolute_url = f"{base_prefix}{line_str}"
                            else:
                                absolute_url = f"{base_prefix}{path_dir}/{line_str}"
                        else:
                            absolute_url = line_str
                        proxied_url = f"{backend_base}/api/proxy/stream?url={urllib.parse.quote(absolute_url, safe='')}"
                        new_lines.append(proxied_url)
                    else:
                        new_lines.append(line)

                return Response(
                    content="\n".join(new_lines).encode("utf-8"),
                    status_code=res.status_code,
                    headers={
                        "Access-Control-Allow-Origin": "*",
                        "Access-Control-Allow-Methods": "GET, OPTIONS",
                        "Access-Control-Allow-Headers": "*",
                        "Content-Type": content_type
                    }
                )
            else:
                return Response(
                    content=content,
                    status_code=res.status_code,
                    headers={
                        "Access-Control-Allow-Origin": "*",
                        "Access-Control-Allow-Methods": "GET, OPTIONS",
                        "Access-Control-Allow-Headers": "*",
                        "Content-Type": content_type
                    }
                )
    except Exception as e:
        return Response(
            content=str(e),
            status_code=502,
            headers={"Access-Control-Allow-Origin": "*", "Content-Type": "text/plain"}
        )

# --- AUTOMATED WHATSAPP BROADCAST RSS FEED ---
@app.get("/api/feed/rss", response_class=Response)
async def get_rss_broadcast_feed():
    """
    XML RSS Feed endpoint for Zapier / Make.com / n8n / IFTTT automation
    to auto-post new movies and live matches to WhatsApp Channel!
    """
    rss_content = f"""<?xml version="1.0" encoding="UTF-8" ?>
<rss version="2.0">
<channel>
  <title>CineSport Hub Updates</title>
  <link>https://isaacranty.github.io/moviehub/</link>
  <description>Latest movies, K-Dramas, and live football match streams on CineSport Hub</description>
  <item>
    <title>⚽ Today's Live Football Matches &amp; Scores</title>
    <link>https://isaacranty.github.io/moviehub/#/football</link>
    <description>Watch Premier League, Champions League, La Liga, and global football matches live on CineSport Hub!</description>
    <pubDate>{datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S GMT")}</pubDate>
  </item>
  <item>
    <title>🎬 New Blockbuster Movies &amp; Series Stream Available</title>
    <link>https://isaacranty.github.io/moviehub/#/movies</link>
    <description>Stream latest 2026 movies, K-Dramas, OSN+ exclusives, and VJ translated cinema.</description>
    <pubDate>{datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S GMT")}</pubDate>
  </item>
</channel>
</rss>"""
    return Response(content=rss_content, media_type="application/xml")

# --- SERVER-SIDE MOVIE DOWNLOADER & WEBSOCKET ENDPOINTS ---
from fastapi import WebSocket, WebSocketDisconnect
from services.downloader import download_and_process_stream
from csh_websockets import ws_manager

@app.get("/api/stream/download/{movie_id}")
async def server_side_movie_download(movie_id: str, url: str, title: str = "Movie"):
    """
    Dynamic Server-Side Movie Downloader:
    Processes video stream on backend server and streams attachment file to user!
    """
    safe_title = "".join(c for c in title if c.isalnum() or c in (" ", "_", "-")).rstrip() + ".mp4"
    return await download_and_process_stream(stream_url=url, filename=safe_title)

@app.websocket("/ws/sports")
async def websocket_sports_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            await ws_manager.broadcast({"type": "chat", "message": data})
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)

# ==========================================================
# GLOBAL FOOTBALL FIXTURES SYSTEM
# Dynamic ESPN league discovery + worldwide fixtures
# ==========================================================

import asyncio
import logging
import re

logger = logging.getLogger(__name__)

ESPN_CORE = "https://sports.core.api.espn.com/v2/sports/soccer"
ESPN_SITE = "https://site.api.espn.com/apis/site/v2/sports/soccer"

POPULAR_LEAGUES = {
    "eng.1": "Premier League",
    "eng.2": "Championship",
    "eng.3": "League One",
    "eng.4": "League Two",
    "eng.5": "National League",
    "eng.fa": "FA Cup",
    "eng.league_cup": "EFL Cup",

    "esp.1": "La Liga",
    "esp.2": "La Liga 2",
    "esp.copa_del_rey": "Copa del Rey",

    "ita.1": "Serie A",
    "ita.2": "Serie B",
    "ita.coppa_italia": "Coppa Italia",

    "ger.1": "Bundesliga",
    "ger.2": "2. Bundesliga",
    "ger.dfb_pokal": "DFB Pokal",

    "fra.1": "Ligue 1",
    "fra.2": "Ligue 2",
    "fra.coupe_de_france": "Coupe de France",

    "ned.1": "Eredivisie",
    "por.1": "Primeira Liga",
    "bel.1": "Belgian Pro League",
    "sco.1": "Scottish Premiership",
    "tur.1": "Turkish Super Lig",
    "gre.1": "Greek Super League",
    "rus.1": "Russian Premier League",

    "usa.1": "MLS",
    "usa.nwsl": "NWSL",
    "mex.1": "Liga MX",
    "bra.1": "Brazil Serie A",
    "arg.1": "Argentina Primera Division",
    "col.1": "Colombia Primera A",

    "ksa.1": "Saudi Pro League",
    "jpn.1": "J1 League",
    "kor.1": "K League 1",
    "aus.1": "A-League",

    "uefa.champions": "UEFA Champions League",
    "uefa.europa": "UEFA Europa League",
    "uefa.europa.conf": "UEFA Conference League",
    "uefa.wchampions": "Women's Champions League",

    "caf.champions": "CAF Champions League",
    "caf.confederation": "CAF Confederation Cup",

    "fifa.world": "FIFA World Cup",
    "fifa.worldq.uefa": "World Cup Qualifiers UEFA",
    "fifa.worldq.conmebol": "World Cup Qualifiers CONMEBOL",
    "fifa.worldq.caf": "World Cup Qualifiers CAF",
    "fifa.worldq.afc": "World Cup Qualifiers AFC",

    "conmebol.libertadores": "Copa Libertadores",
    "conmebol.sudamericana": "Copa Sudamericana",

    "afc.champions": "AFC Champions League",
    "concacaf.champions": "CONCACAF Champions Cup",
}

LEAGUES_CACHE = {}
LEAGUES_CACHE_TIME = None
LEAGUES_CACHE_TTL = 3600


async def discover_espn_leagues(client):
    global LEAGUES_CACHE, LEAGUES_CACHE_TIME
    now = datetime.utcnow()

    if (
        LEAGUES_CACHE
        and LEAGUES_CACHE_TIME
        and (now - LEAGUES_CACHE_TIME).total_seconds()
        < LEAGUES_CACHE_TTL
    ):
        return LEAGUES_CACHE

    discovered = dict(POPULAR_LEAGUES)

    try:
        url = f"{ESPN_CORE}/leagues"
        response = await client.get(url, params={"limit": 1000})
        response.raise_for_status()
        data = response.json()
        items = data.get("items", [])

        for item in items:
            ref = item.get("$ref", "")
            match = re.search(r"/leagues/([^/?]+)", ref)
            if not match:
                continue
            slug = match.group(1)
            discovered.setdefault(
                slug,
                slug.replace(".", " ").replace("_", " ").title()
            )

        LEAGUES_CACHE = discovered
        LEAGUES_CACHE_TIME = now
    except Exception as exc:
        logger.warning("League discovery failed: %s", exc)

    return discovered


async def fetch_league_fixtures(
    client,
    semaphore,
    league_slug,
    league_name,
    date_string
):
    results = []
    url = f"{ESPN_SITE}/{league_slug}/scoreboard"

    async with semaphore:
        try:
            response = await client.get(
                url,
                params={"dates": date_string, "limit": 500}
            )

            if response.status_code != 200:
                return results

            data = response.json()

            for event in data.get("events", []):
                competitions = event.get("competitions", [])
                if not competitions:
                    continue

                competition = competitions[0]
                competitors = competition.get("competitors", [])

                if len(competitors) < 2:
                    continue

                home = next(
                    (team for team in competitors if team.get("homeAway") == "home"),
                    competitors[0]
                )

                away = next(
                    (team for team in competitors if team.get("homeAway") == "away"),
                    competitors[1]
                )

                home_team = home.get("team", {})
                away_team = away.get("team", {})

                status = event.get("status", {}).get("type", {})
                match_id = str(event.get("id", ""))

                if not match_id:
                    continue

                results.append({
                    "match_id": match_id,
                    "league_name": league_name,
                    "league_id": league_slug,
                    "home_team": home_team.get("displayName", "Home"),
                    "away_team": away_team.get("displayName", "Away"),
                    "home_logo": home_team.get("logo", ""),
                    "away_logo": away_team.get("logo", ""),
                    "home_score": str(home.get("score", "0")),
                    "away_score": str(away.get("score", "0")),
                    "status_state": status.get("state", "pre"),
                    "status_detail": status.get("shortDetail", "Scheduled"),
                    "kickoff_time": event.get("date", "")
                })

        except Exception as exc:
            logger.warning("Fixture fetch failed for %s: %s", league_slug, exc)

    return results


@app.get("/api/sports/leagues")
async def get_global_leagues():
    async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
        leagues = await discover_espn_leagues(client)

    return [
        {
            "id": slug,
            "name": name
        }
        for slug, name in sorted(
            leagues.items(),
            key=lambda item: item[1].lower()
        )
    ]


@app.get("/api/sports/fixtures")
async def get_sports_fixtures(
    league: str = "all",
    date: str = "today",
    db: Session = Depends(get_db)
):
    EAT_OFFSET = timezone(timedelta(hours=3))
    now_eat = datetime.now(EAT_OFFSET)
    today_eat = now_eat.date()

    if date == "tomorrow":
        selected_date = today_eat + timedelta(days=1)
    elif date == "yesterday":
        selected_date = today_eat - timedelta(days=1)
    else:
        selected_date = today_eat

    date_string = selected_date.strftime("%Y%m%d")
    selected_date_prefix = selected_date.strftime("%Y-%m-%d")

    async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
        leagues_map = await discover_espn_leagues(client)

        if league == "all":
            leagues_to_fetch = list(leagues_map.items())
        else:
            if league not in leagues_map:
                raise HTTPException(
                    status_code=404,
                    detail="League not found in ESPN directory"
                )
            leagues_to_fetch = [(league, leagues_map[league])]

        semaphore = asyncio.Semaphore(15)

        tasks = [
            fetch_league_fixtures(
                client,
                semaphore,
                slug,
                name,
                date_string
            )
            for slug, name in leagues_to_fetch
        ]

        results = await asyncio.gather(*tasks, return_exceptions=True)

    fixtures = []

    for result in results:
        if isinstance(result, Exception):
            continue
        fixtures.extend(result)

    # Filter strictly to selected date
    fixtures = [
        item for item in fixtures
        if not item.get("kickoff_time") or item["kickoff_time"].startswith(selected_date_prefix) or item.get("status_state") == "in"
    ]

    if league != "all":
        league_name = leagues_map.get(league, league)
        fixtures = [
            item for item in fixtures
            if item["league_id"] == league or item["league_name"].lower() == league_name.lower()
        ]
        if not fixtures:
            db_fixtures = db.query(MatchFixture).filter(MatchFixture.league_name == league_name).all()
            for f in db_fixtures:
                if f.kickoff_time and f.kickoff_time.startswith(selected_date_prefix):
                    fixtures.append({
                        "match_id": f.match_id,
                        "league_id": league,
                        "league_name": f.league_name,
                        "home_team": f.home_team,
                        "away_team": f.away_team,
                        "home_logo": f.home_logo,
                        "away_logo": f.away_logo,
                        "home_score": f.home_score,
                        "away_score": f.away_score,
                        "status_state": f.status_state,
                        "status_detail": f.status_detail,
                        "kickoff_time": f.kickoff_time
                    })

    for item in fixtures:
        existing = (
            db.query(MatchFixture)
            .filter(MatchFixture.match_id == item["match_id"])
            .first()
        )

        if existing:
            existing.league_name = item["league_name"]
            existing.home_team = item["home_team"]
            existing.away_team = item["away_team"]
            existing.home_logo = item["home_logo"]
            existing.away_logo = item["away_logo"]
            existing.home_score = item["home_score"]
            existing.away_score = item["away_score"]
            existing.status_state = item["status_state"]
            existing.status_detail = item["status_detail"]
            existing.kickoff_time = item["kickoff_time"]
            existing.updated_at = datetime.utcnow()
        else:
            db.add(
                MatchFixture(
                    match_id=item["match_id"],
                    league_name=item["league_name"],
                    home_team=item["home_team"],
                    away_team=item["away_team"],
                    home_logo=item["home_logo"],
                    away_logo=item["away_logo"],
                    home_score=item["home_score"],
                    away_score=item["away_score"],
                    status_state=item["status_state"],
                    status_detail=item["status_detail"],
                    kickoff_time=item["kickoff_time"]
                )
            )

    db.commit()

    return [
        {
            "id": item["match_id"],
            "league_id": item["league_id"],
            "league_name": item["league_name"],
            "home_team": item["home_team"],
            "away_team": item["away_team"],
            "home_logo": item["home_logo"],
            "away_logo": item["away_logo"],
            "home_score": item["home_score"],
            "away_score": item["away_score"],
            "status_state": item["status_state"],
            "status_detail": item["status_detail"],
            "kickoff_time": item["kickoff_time"]
        }
        for item in sorted(
            fixtures,
            key=lambda x: x["kickoff_time"]
        )
    ]

ADMIN_MASTER_KEY = os.getenv("ADMIN_MASTER_KEY", "")

def verify_admin_access(request: Request, db: Session = Depends(get_db)):
    master_key = request.headers.get("x-admin-master-key") or request.query_params.get("admin_key")
    if master_key and ADMIN_MASTER_KEY and master_key == ADMIN_MASTER_KEY:
        return True

    auth_header = request.headers.get("authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ")[1]
        try:
            user = get_current_user(token=token, db=db)
            if user and user.is_admin:
                return True
        except Exception:
            pass

    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin authorization required")

# --- USER FEEDBACK & VISITOR ANALYTICS ---
@app.post("/api/feedback")
async def submit_feedback(request: Request, db: Session = Depends(get_db)):
    data = await request.json()
    fb = Feedback(
        name=data.get("name", "Anonymous User"),
        email=data.get("email", "No Email"),
        category=data.get("category", "General"),
        rating=int(data.get("rating", 5)),
        message=data.get("message", "")
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return {"status": "ok", "message": "Thank you for your feedback!"}

@app.post("/api/analytics/visit")
async def log_visitor(request: Request, db: Session = Depends(get_db)):
    try:
        data = await request.json()
        ip_addr = request.client.host if request.client else "127.0.0.1"
        user_agent = request.headers.get("user-agent", "Unknown")
        page_viewed = data.get("page", "#/home")

        log = VisitorLog(ip_address=ip_addr, user_agent=user_agent, page_viewed=page_viewed)
        db.add(log)
        db.commit()
    except Exception:
        pass
    return {"status": "ok"}

@app.get("/api/admin/feedbacks")
def admin_get_feedbacks(db: Session = Depends(get_db), admin: bool = Depends(verify_admin_access)):
    feedbacks = db.query(Feedback).order_by(Feedback.created_at.desc()).all()
    return [
        {
            "id": f.id,
            "name": f.name,
            "email": f.email,
            "category": f.category,
            "rating": f.rating,
            "message": f.message,
            "created_at": f.created_at.isoformat()
        }
        for f in feedbacks
    ]

@app.get("/api/admin/analytics")
def admin_analytics(db: Session = Depends(get_db), admin: bool = Depends(verify_admin_access)):
    total_visits = db.query(VisitorLog).count()
    recent_visits = db.query(VisitorLog).order_by(VisitorLog.visited_at.desc()).limit(20).all()
    registered_users = db.query(User).order_by(User.created_at.desc()).all()

    return {
        "total_visits": total_visits,
        "recent_visits": [
            {
                "ip": v.ip_address,
                "page": v.page_viewed,
                "visited_at": v.visited_at.isoformat()
            }
            for v in recent_visits
        ],
        "registered_users": [
            {
                "id": u.id,
                "email": u.email,
                "is_admin": u.is_admin,
                "is_active": u.is_active,
                "created_at": u.created_at.isoformat()
            }
            for u in registered_users
        ]
    }

# --- ADMIN DASHBOARD ---
@app.get("/api/admin/stats")
def admin_stats(db: Session = Depends(get_db), admin: bool = Depends(verify_admin_access)):
    total_users = db.query(User).count()
    total_profiles = db.query(Profile).count()
    total_reviews = db.query(Review).count()
    return {
        "total_users": total_users,
        "total_profiles": total_profiles,
        "total_reviews": total_reviews
    }

@app.get("/api/admin/users")
def admin_get_users(db: Session = Depends(get_db), admin: bool = Depends(verify_admin_access)):
    users = db.query(User).all()
    return [{"id": u.id, "email": u.email, "is_admin": u.is_admin, "created_at": u.created_at} for u in users]

@app.post("/api/admin/announcements", response_model=AnnouncementResponse)
def create_announcement(ann: AnnouncementCreate, db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    new_ann = Announcement(**ann.dict())
    db.add(new_ann)
    db.commit()
    db.refresh(new_ann)
    return new_ann
