from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime

class UserCreate(BaseModel):
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class ProfileCreate(BaseModel):
    name: str
    avatar_url: Optional[str] = None

class ProfileResponse(BaseModel):
    id: int
    name: str
    avatar_url: str

    class Config:
        from_attributes = True

class FavouriteCreate(BaseModel):
    title_id: str
    title: str
    poster: Optional[str] = None
    year: Optional[str] = None
    kind: Optional[str] = None
    imdb_rating: Optional[str] = None

class FavouriteResponse(FavouriteCreate):
    id: int

    class Config:
        from_attributes = True

class WatchHistoryUpdate(BaseModel):
    title_id: str
    title: str
    poster: Optional[str] = None
    season: Optional[int] = 1
    episode: Optional[int] = 1
    progress_seconds: Optional[float] = 0.0
    duration_seconds: Optional[float] = 0.0

class WatchHistoryResponse(WatchHistoryUpdate):
    id: int
    updated_at: datetime

    class Config:
        from_attributes = True

class ReviewCreate(BaseModel):
    title_id: str
    rating: float
    comment: Optional[str] = None

class ReviewResponse(ReviewCreate):
    id: int
    user_id: int
    created_at: datetime

    class Config:
        from_attributes = True

class AnnouncementCreate(BaseModel):
    title: str
    message: str
    active: Optional[bool] = True

class AnnouncementResponse(AnnouncementCreate):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True
