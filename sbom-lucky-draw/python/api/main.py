"""
FastAPI application entrypoint for Lucky Draw API.
Multi-module: imports from core/.
"""

import random
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from jose import JWTError, jwt

from core.database import get_db, init_db
from core.models import User, Prize, Draw, DrawEntry
from core.auth import (
    authenticate_user,
    create_access_token,
    get_password_hash,
    get_user_by_username,
    SECRET_KEY,
    ALGORITHM,
)
from api.schemas import (
    UserCreate, UserOut, Token, PrizeCreate, PrizeOut,
    DrawCreate, DrawOut, DrawEntryOut, WinnerInfo
)

app = FastAPI(
    title="Lucky Draw API (Python)",
    description="SBOM test project - Lucky Draw system",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    user = get_user_by_username(db, username)
    if user is None:
        raise credentials_exception
    return user


def get_current_admin(user: User = Depends(get_current_user)) -> User:
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="Admin privileges required")
    return user


@app.on_event("startup")
def on_startup():
    init_db()
    # Seed a default admin if none exists
    db = next(get_db())
    try:
        if not db.query(User).filter(User.username == "admin").first():
            admin = User(
                email="admin@lucky.draw",
                username="admin",
                hashed_password=get_password_hash("admin123"),
                is_admin=True,
            )
            db.add(admin)
            db.commit()
    finally:
        db.close()


# ---------- Auth ----------

@app.post("/auth/register", response_model=UserOut, status_code=201)
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    if db.query(User).filter(
        (User.username == user_in.username) | (User.email == user_in.email)
    ).first():
        raise HTTPException(status_code=400, detail="Username or email already registered")
    user = User(
        email=user_in.email,
        username=user_in.username,
        hashed_password=get_password_hash(user_in.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@app.post("/auth/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    token = create_access_token(data={"sub": user.username})
    return {"access_token": token, "token_type": "bearer"}


@app.get("/auth/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user


# ---------- Prizes (admin) ----------

@app.post("/prizes", response_model=PrizeOut, status_code=201)
def create_prize(
    prize_in: PrizeCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    prize = Prize(**prize_in.model_dump())
    db.add(prize)
    db.commit()
    db.refresh(prize)
    return prize


@app.get("/prizes", response_model=List[PrizeOut])
def list_prizes(db: Session = Depends(get_db)):
    return db.query(Prize).filter(Prize.is_active == True).all()


# ---------- Draws ----------

@app.post("/draws", response_model=DrawOut, status_code=201)
def create_draw(
    draw_in: DrawCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    prize = db.query(Prize).filter(Prize.id == draw_in.prize_id).first()
    if not prize:
        raise HTTPException(status_code=404, detail="Prize not found")
    draw = Draw(**draw_in.model_dump())
    db.add(draw)
    db.commit()
    db.refresh(draw)
    return draw


@app.get("/draws", response_model=List[DrawOut])
def list_draws(db: Session = Depends(get_db)):
    return db.query(Draw).order_by(Draw.created_at.desc()).all()


@app.get("/draws/{draw_id}", response_model=DrawOut)
def get_draw(draw_id: int, db: Session = Depends(get_db)):
    draw = db.query(Draw).filter(Draw.id == draw_id).first()
    if not draw:
        raise HTTPException(status_code=404, detail="Draw not found")
    return draw


@app.post("/draws/{draw_id}/enter", response_model=DrawEntryOut, status_code=201)
def enter_draw(
    draw_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    draw = db.query(Draw).filter(Draw.id == draw_id).first()
    if not draw:
        raise HTTPException(status_code=404, detail="Draw not found")
    if draw.status != "open":
        raise HTTPException(status_code=400, detail="Draw is not open")
    existing = db.query(DrawEntry).filter(
        DrawEntry.draw_id == draw_id,
        DrawEntry.user_id == current_user.id,
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Already entered this draw")
    entry_count = db.query(DrawEntry).filter(DrawEntry.draw_id == draw_id).count()
    if entry_count >= draw.max_entries:
        raise HTTPException(status_code=400, detail="Draw is full")
    entry = DrawEntry(draw_id=draw_id, user_id=current_user.id)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


@app.post("/draws/{draw_id}/draw-winner", response_model=WinnerInfo)
def draw_winner(
    draw_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    """Randomly select a winner from entries."""
    draw = db.query(Draw).filter(Draw.id == draw_id).first()
    if not draw:
        raise HTTPException(status_code=404, detail="Draw not found")
    if draw.status != "open":
        raise HTTPException(status_code=400, detail="Draw already closed or drawn")
    entries = db.query(DrawEntry).filter(DrawEntry.draw_id == draw_id).all()
    if not entries:
        raise HTTPException(status_code=400, detail="No entries to draw from")
    winner_entry = random.choice(entries)
    draw.winner_id = winner_entry.user_id
    draw.status = "drawn"
    draw.drawn_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(draw)
    winner = db.query(User).filter(User.id == draw.winner_id).first()
    prize = db.query(Prize).filter(Prize.id == draw.prize_id).first()
    return WinnerInfo(
        draw_id=draw.id,
        title=draw.title,
        winner_username=winner.username if winner else None,
        prize_name=prize.name if prize else "Unknown",
        drawn_at=draw.drawn_at,
    )


@app.get("/admin/history", response_model=List[WinnerInfo])
def admin_history(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    draws = db.query(Draw).filter(Draw.status == "drawn").order_by(Draw.drawn_at.desc()).all()
    result = []
    for d in draws:
        winner = db.query(User).filter(User.id == d.winner_id).first() if d.winner_id else None
        prize = db.query(Prize).filter(Prize.id == d.prize_id).first()
        result.append(WinnerInfo(
            draw_id=d.id,
            title=d.title,
            winner_username=winner.username if winner else None,
            prize_name=prize.name if prize else "Unknown",
            drawn_at=d.drawn_at,
        ))
    return result


@app.get("/health")
def health():
    return {"status": "ok", "service": "python-lucky-draw"}
