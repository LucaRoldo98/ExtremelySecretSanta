"""SQLAlchemy repository implementations."""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets

from sqlalchemy import select

from database import Database
from domain import Group, Session
from orm_models import ParticipantTokenRecord, SessionRecord, WebGroupRecord
from repositories import SessionRepository, WebAccessRepository, WebGroup, WebGroupAccess
from session_codec import session_from_dict, session_to_dict


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class SqlAlchemySessionRepository(SessionRepository):
    def __init__(self, database: Database):
        self.database = database

    def load(self, chat_id: int, title: str = "") -> Session:
        with self.database.session() as db:
            record = db.get(SessionRecord, chat_id)
            if record is None:
                return Session(Group(chat_id, title))
            return session_from_dict(chat_id, json.loads(record.payload), title)

    def save(self, session: Session) -> None:
        payload = json.dumps(session_to_dict(session), ensure_ascii=False)
        with self.database.session() as db:
            record = db.get(SessionRecord, session.chat_id)
            if record is None:
                db.add(SessionRecord(chat_id=session.chat_id, payload=payload))
            else:
                record.payload = payload
            db.commit()

    def find_all_by_user(self, user_id: int) -> list[Session]:
        with self.database.session() as db:
            records = db.scalars(select(SessionRecord)).all()
        sessions = []
        for record in records:
            session = session_from_dict(record.chat_id, json.loads(record.payload))
            if session.started and any(user.id == user_id for user in session.participants):
                sessions.append(session)
        return sessions

    def find_by_user(self, user_id: int) -> Session | None:
        sessions = self.find_all_by_user(user_id)
        return sessions[0] if sessions else None


class SqlAlchemyWebAccessRepository(WebAccessRepository):
    def __init__(self, database: Database):
        self.database = database

    def create_web_group(self, title: str) -> WebGroupAccess:
        invite_token = secrets.token_urlsafe(24)
        admin_token = secrets.token_urlsafe(32)
        with self.database.session() as db:
            record = WebGroupRecord(title=title, invite_token_hash=_hash_token(invite_token), admin_token_hash=_hash_token(admin_token))
            db.add(record)
            db.commit()
            db.refresh(record)
            return WebGroupAccess(record.id, title, invite_token, admin_token)

    def get_web_group(self, group_id: int) -> WebGroup | None:
        with self.database.session() as db:
            record = db.get(WebGroupRecord, group_id)
            return WebGroup(record.id, record.title) if record else None

    def verify_group_token(self, group_id: int, token: str, kind: str) -> bool:
        if kind not in {"invite", "admin"}:
            return False
        with self.database.session() as db:
            record = db.get(WebGroupRecord, group_id)
            expected = getattr(record, f"{kind}_token_hash", None) if record else None
            return bool(expected and hmac.compare_digest(expected, _hash_token(token)))

    def create_participant_token(self, group_id: int, user_id: int) -> str:
        token = secrets.token_urlsafe(32)
        with self.database.session() as db:
            record = db.get(ParticipantTokenRecord, {"group_id": group_id, "user_id": user_id})
            if record is None:
                db.add(ParticipantTokenRecord(group_id=group_id, user_id=user_id, token_hash=_hash_token(token)))
            else:
                record.token_hash = _hash_token(token)
            db.commit()
        return token

    def verify_participant_token(self, group_id: int, user_id: int, token: str) -> bool:
        with self.database.session() as db:
            record = db.get(ParticipantTokenRecord, {"group_id": group_id, "user_id": user_id})
            return bool(record and hmac.compare_digest(record.token_hash, _hash_token(token)))
