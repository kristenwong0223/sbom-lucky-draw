"""
Core domain models for the Lucky Draw system.
Shared across API and worker modules.
"""

from datetime import datetime
from typing import Optional, List
from sqlalchemy import (
    Column, Integer, String, DateTime, Boolean, ForeignKey, Text, Float
)
from sqlalchemy.orm import relationship, declarative_base
from sqlalchemy.sql import func

Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_admin = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    entries = relationship("DrawEntry", back_populates="user")
    wins = relationship("Draw", back_populates="winner", foreign_keys="Draw.winner_id")


class Prize(Base):
    __tablename__ = "prizes"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    value = Column(Float, default=0.0)
    quantity = Column(Integer, default=1)
    is_active = Column(Boolean, default=True)

    draws = relationship("Draw", back_populates="prize")


class Draw(Base):
    __tablename__ = "draws"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    prize_id = Column(Integer, ForeignKey("prizes.id"), nullable=False)
    status = Column(String(50), default="open")  # open, closed, drawn
    winner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    drawn_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    max_entries = Column(Integer, default=100)

    prize = relationship("Prize", back_populates="draws")
    winner = relationship("User", back_populates="wins", foreign_keys=[winner_id])
    entries = relationship("DrawEntry", back_populates="draw")


class DrawEntry(Base):
    __tablename__ = "draw_entries"

    id = Column(Integer, primary_key=True, index=True)
    draw_id = Column(Integer, ForeignKey("draws.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    entered_at = Column(DateTime(timezone=True), server_default=func.now())

    draw = relationship("Draw", back_populates="entries")
    user = relationship("User", back_populates="entries")
