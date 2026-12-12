import sys
import os
import urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import httpx
from fastapi import FastAPI, Depends, HTTPException, status, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime

from database import engine, Base, get_db
from models import User, Profile, Favourite, WatchHistory, Review, Announcement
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
        # Collect client query parameters and attach TMDB_API_KEY
        params = dict(request.query_params)
        params["api_key"] = TMDB_API_KEY
        async with httpx.AsyncClient(timeout=10.0) as client:
            url = f"https://api.themoviedb.org/3/{path}"
            response = await client.get(url, params=params)
            if response.status_code == 404:
                return {"results": []}
            return response.json()
    except Exception as e:
        return {"error": str(e), "results": []}

# --- STREAM CORS PROXY ---
@app.get("/api/proxy/stream")
async def stream_proxy(url: str, request: Request):
    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            res = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            content_type = res.headers.get("content-type", "application/vnd.apple.mpegurl")
            content = res.content

            # If it's an m3u8 playlist, rewrite relative URLs to go through absolute backend proxy
            if ".m3u" in url or "m3u" in content_type or b"#EXTM3U" in content:
                parsed_base = urllib.parse.urlparse(url)
                base_prefix = f"{parsed_base.scheme}://{parsed_base.netloc}"
                path_dir = os.path.dirname(parsed_base.path)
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
                content = "\n".join(new_lines).encode("utf-8")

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
        return Response(content=str(e), status_code=500)

# --- ADMIN DASHBOARD ---
@app.get("/api/admin/stats")
def admin_stats(db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    total_users = db.query(User).count()
    total_profiles = db.query(Profile).count()
    total_reviews = db.query(Review).count()
    return {
        "total_users": total_users,
        "total_profiles": total_profiles,
        "total_reviews": total_reviews
    }

@app.get("/api/admin/users")
def admin_get_users(db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    users = db.query(User).all()
    return [{"id": u.id, "email": u.email, "is_admin": u.is_admin, "created_at": u.created_at} for u in users]

@app.post("/api/admin/announcements", response_model=AnnouncementResponse)
def create_announcement(ann: AnnouncementCreate, db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    new_ann = Announcement(**ann.dict())
    db.add(new_ann)
    db.commit()
    db.refresh(new_ann)
    return new_ann
