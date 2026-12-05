"""SQLAlchemy persistence models; these are not domain entities."""

from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class SessionRecord(Base):
    __tablename__ = "sessions"
    chat_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    payload: Mapped[str] = mapped_column(Text, nullable=False)


class WebGroupRecord(Base):
    __tablename__ = "web_groups"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    invite_token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    admin_token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class ParticipantTokenRecord(Base):
    __tablename__ = "participant_tokens"
    group_id: Mapped[int] = mapped_column(ForeignKey("web_groups.id"), primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
