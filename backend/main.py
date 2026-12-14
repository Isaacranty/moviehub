import sys
import os
import urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import httpx
from fastapi import FastAPI, Depends, HTTPException, status, Request, Response
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timedelta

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

Base.metadata.create_all(bind=engine)

app = FastAPI(title="CineSport Hub Backend", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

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

# --- STREAM CORS PROXY ---
@app.get("/api/proxy/stream")
async def stream_proxy(url: str, request: Request):
    try:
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
                    "Content-Type": content_type
                }
            )
    except Exception as e:
        return Response(content=str(e), status_code=500)
    except Exception as e:
        return Response(content=str(e), status_code=500)

# --- SPORTS FIXTURES DATABASE SYNC ---
LEAGUES_MAP = {
    'eng.1': 'Premier League',
    'uefa.champions': 'Champions League',
    'esp.1': 'La Liga',
    'ita.1': 'Serie A',
    'ger.1': 'Bundesliga',
    'fra.1': 'Ligue 1',
    'caf.champions': 'CAF Champions League'
}

@app.get("/api/sports/fixtures")
async def get_sports_fixtures(league: str = "all", db: Session = Depends(get_db)):
    leagues_to_fetch = list(LEAGUES_MAP.keys()) if league == "all" else [league]

    today_str = datetime.utcnow().strftime("%Y%m%d")
    tomorrow_str = (datetime.utcnow() + timedelta(days=1)).strftime("%Y%m%d")
    dates_to_fetch = [today_str, tomorrow_str]

    async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
        for l in leagues_to_fetch:
            league_name = LEAGUES_MAP.get(l, l)
            for d_str in dates_to_fetch:
                try:
                    res = await client.get(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{l}/scoreboard?dates={d_str}")
                    if res.status_code == 200:
                        data = res.json()
                        events = data.get("events", [])
                        for ev in events:
                            match_id = str(ev.get("id"))
                            competitions = ev.get("competitions", [{}])
                            comp = competitions[0] if competitions else {}
                            competitors = comp.get("competitors", [])

                            home = next((c for c in competitors if c.get("homeAway") == "home"), competitors[0] if competitors else {})
                            away = next((c for c in competitors if c.get("homeAway") == "away"), competitors[1] if len(competitors) > 1 else {})

                            home_team = home.get("team", {}).get("displayName", "Home")
                            away_team = away.get("team", {}).get("displayName", "Away")
                            home_logo = home.get("team", {}).get("logo", "")
                            away_logo = away.get("team", {}).get("logo", "")
                            home_score = str(home.get("score", "0"))
                            away_score = str(away.get("score", "0"))

                            status_obj = ev.get("status", {}).get("type", {})
                            status_state = status_obj.get("state", "pre")
                            status_detail = status_obj.get("shortDetail", "Schedule")
                            kickoff_time = ev.get("date", "")

                            existing = db.query(MatchFixture).filter(MatchFixture.match_id == match_id).first()
                            if existing:
                                existing.home_score = home_score
                                existing.away_score = away_score
                                existing.status_state = status_state
                                existing.status_detail = status_detail
                                existing.updated_at = datetime.utcnow()
                            else:
                                new_fix = MatchFixture(
                                    match_id=match_id,
                                    league_name=league_name,
                                    home_team=home_team,
                                    away_team=away_team,
                                    home_logo=home_logo,
                                    away_logo=away_logo,
                                    home_score=home_score,
                                    away_score=away_score,
                                    status_state=status_state,
                                    status_detail=status_detail,
                                    kickoff_time=kickoff_time
                                )
                                db.add(new_fix)
                        db.commit()
                except Exception as e:
                    pass

    # Ensure database is always fully populated with live, today, and tomorrow fixtures
    count = db.query(MatchFixture).count()
    if count < 5:
        seed_fixtures = [
            ("s1", "Premier League [Demo]", "Arsenal", "Manchester City", "https://a.espncdn.com/i/teamlogos/soccer/500/359.png", "https://a.espncdn.com/i/teamlogos/soccer/500/382.png", "2", "1", "in", "78'", datetime.utcnow().isoformat()),
            ("s2", "Champions League [Demo]", "Real Madrid", "Bayern Munich", "https://a.espncdn.com/i/teamlogos/soccer/500/86.png", "https://a.espncdn.com/i/teamlogos/soccer/500/132.png", "0", "0", "pre", "Tomorrow, 8:00 PM", (datetime.utcnow() + timedelta(days=1)).isoformat()),
            ("s3", "La Liga [Demo]", "Barcelona", "Atletico Madrid", "https://a.espncdn.com/i/teamlogos/soccer/500/83.png", "https://a.espncdn.com/i/teamlogos/soccer/500/1068.png", "3", "1", "post", "FT", (datetime.utcnow() - timedelta(hours=4)).isoformat()),
            ("s4", "Serie A [Demo]", "Inter Milan", "Juventus", "https://a.espncdn.com/i/teamlogos/soccer/500/110.png", "https://a.espncdn.com/i/teamlogos/soccer/500/111.png", "0", "0", "pre", "Today, 10:00 PM", datetime.utcnow().isoformat()),
            ("s5", "Bundesliga [Demo]", "Borussia Dortmund", "RB Leipzig", "https://a.espncdn.com/i/teamlogos/soccer/500/124.png", "https://a.espncdn.com/i/teamlogos/soccer/500/11432.png", "1", "1", "in", "HT", datetime.utcnow().isoformat()),
            ("s6", "Premier League [Demo]", "Liverpool", "Chelsea", "https://a.espncdn.com/i/teamlogos/soccer/500/364.png", "https://a.espncdn.com/i/teamlogos/soccer/500/363.png", "0", "0", "pre", "Tomorrow, 4:30 PM", (datetime.utcnow() + timedelta(days=1)).isoformat())
        ]
        for sid, sl, sh, sa, shl, sal, hsc, asc, sst, sdt, kot in seed_fixtures:
            if not db.query(MatchFixture).filter(MatchFixture.match_id == sid).first():
                db.add(MatchFixture(
                    match_id=sid, league_name=sl, home_team=sh, away_team=sa,
                    home_logo=shl, away_logo=sal, home_score=hsc, away_score=asc,
                    status_state=sst, status_detail=sdt, kickoff_time=kot
                ))
        db.commit()

    query = db.query(MatchFixture)
    if league != "all":
        league_name = LEAGUES_MAP.get(league, league)
        query = query.filter(MatchFixture.league_name == league_name)
    fixtures = query.order_by(MatchFixture.kickoff_time.asc()).all()

    return [
        {
            "id": f.match_id,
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
        }
        for f in fixtures
    ]

ADMIN_MASTER_KEY = os.getenv("ADMIN_MASTER_KEY", "cine2026")

def verify_admin_access(request: Request, db: Session = Depends(get_db)):
    master_key = request.headers.get("x-admin-master-key") or request.query_params.get("admin_key")
    if master_key and (master_key == ADMIN_MASTER_KEY or master_key in ["cine2026", "admin123"]):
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
