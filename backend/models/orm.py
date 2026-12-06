"""SQLAlchemy persistence models; these are not domain entities."""

from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from backend.repositories.database import Base


class SessionRecord(Base):
    __tablename__ = "sessions"
    chat_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    created_at: Mapped[str] = mapped_column(String(64), nullable=False)


class UserRecord(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str | None] = mapped_column(String(100), nullable=True)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    last_name: Mapped[str | None] = mapped_column(String(100), nullable=True)


class UserMessageRecord(Base):
    __tablename__ = "user_messages"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    command: Mapped[str] = mapped_column(String(100), primary_key=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)


class SessionParticipantRecord(Base):
    __tablename__ = "session_participants"
    session_id: Mapped[int] = mapped_column(ForeignKey("sessions.chat_id"), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)


class CircleHistoryRecord(Base):
    __tablename__ = "circle_history"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("sessions.chat_id"), nullable=False)
    circle_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[str] = mapped_column(String(64), nullable=False)
    label: Mapped[str] = mapped_column(String(150), nullable=False, default="")
    draw_date: Mapped[str | None] = mapped_column(String(32), nullable=True)


class CircleHistoryParticipantRecord(Base):
    __tablename__ = "circle_history_participants"
    history_id: Mapped[int] = mapped_column(ForeignKey("circle_history.id"), primary_key=True)
    position: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)


class CurrentCircleParticipantRecord(Base):
    __tablename__ = "current_circle_participants"
    session_id: Mapped[int] = mapped_column(ForeignKey("sessions.chat_id"), primary_key=True)
    position: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)


class ConfirmationRecord(Base):
    __tablename__ = "confirmations"
    session_id: Mapped[int] = mapped_column(ForeignKey("sessions.chat_id"), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)


class BlockedPairRecord(Base):
    __tablename__ = "blocked_pairs"
    session_id: Mapped[int] = mapped_column(ForeignKey("sessions.chat_id"), primary_key=True)
    user_a_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    user_b_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)


class WebGroupRecord(Base):
    __tablename__ = "web_groups"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    invite_token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    admin_token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    __table_args__ = (Index("uq_web_groups_title_ci", func.lower(title), unique=True),)


class ParticipantTokenRecord(Base):
    __tablename__ = "participant_tokens"
    group_id: Mapped[int] = mapped_column(ForeignKey("web_groups.id"), primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
