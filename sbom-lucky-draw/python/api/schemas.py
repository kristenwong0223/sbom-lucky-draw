"""
Pydantic schemas for request/response validation.
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)


class UserLogin(BaseModel):
    username: str
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    username: str
    is_admin: bool
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class PrizeCreate(BaseModel):
    name: str
    description: Optional[str] = None
    value: float = 0.0
    quantity: int = 1


class PrizeOut(BaseModel):
    id: int
    name: str
    description: Optional[str]
    value: float
    quantity: int
    is_active: bool

    class Config:
        from_attributes = True


class DrawCreate(BaseModel):
    title: str
    description: Optional[str] = None
    prize_id: int
    max_entries: int = 100


class DrawOut(BaseModel):
    id: int
    title: str
    description: Optional[str]
    prize_id: int
    status: str
    winner_id: Optional[int]
    drawn_at: Optional[datetime]
    created_at: datetime
    max_entries: int

    class Config:
        from_attributes = True


class DrawEntryOut(BaseModel):
    id: int
    draw_id: int
    user_id: int
    entered_at: datetime

    class Config:
        from_attributes = True


class WinnerInfo(BaseModel):
    draw_id: int
    title: str
    winner_username: Optional[str]
    prize_name: str
    drawn_at: Optional[datetime]
