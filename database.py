"""SQLAlchemy database setup, kept outside the domain layer."""

from __future__ import annotations

from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session as DbSession, sessionmaker


class Base(DeclarativeBase):
    pass


class Database:
    def __init__(self, filename: str = "data/secretsanta.sqlite3"):
        self.filename = filename
        if filename.startswith("sqlite:///"):
            url = filename
        else:
            Path(filename).parent.mkdir(parents=True, exist_ok=True)
            url = f"sqlite:///{filename}"
        connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        self.engine = create_engine(url, connect_args=connect_args, future=True)
        self.session_factory = sessionmaker(bind=self.engine, expire_on_commit=False, class_=DbSession)

    def session(self) -> DbSession:
        return self.session_factory()

    def create_tables(self) -> None:
        from orm_models import ParticipantTokenRecord, SessionRecord, WebGroupRecord  # noqa: F401
        Base.metadata.create_all(self.engine)
