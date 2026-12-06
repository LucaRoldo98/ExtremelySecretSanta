"""SQLAlchemy repository implementations."""

from __future__ import annotations

import hashlib
import hmac
import secrets

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError

from backend.domain.models import BlockedPair, Circle, CircleHistory, Group, Session, User
from backend.repositories.database import Database
from backend.models.orm import (
    BlockedPairRecord,
    CircleHistoryParticipantRecord,
    CircleHistoryRecord,
    ConfirmationRecord,
    CurrentCircleParticipantRecord,
    ParticipantTokenRecord,
    SessionParticipantRecord,
    SessionRecord,
    UserMessageRecord,
    UserRecord,
    WebGroupRecord,
)
from backend.repositories.repositories import DuplicateGroupName, SessionRepository, WebAccessRepository, WebGroup, WebGroupAccess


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

            users = self._load_users(db)
            participant_ids = db.scalars(select(SessionParticipantRecord.user_id).where(SessionParticipantRecord.session_id == chat_id)).all()
            participants = [users[user_id] for user_id in participant_ids]

            circle_rows = db.scalars(
                select(CurrentCircleParticipantRecord).where(CurrentCircleParticipantRecord.session_id == chat_id).order_by(CurrentCircleParticipantRecord.position)
            ).all()
            circle = Circle(tuple(users[row.user_id] for row in circle_rows)) if circle_rows else None

            history = []
            history_rows = db.scalars(select(CircleHistoryRecord).where(CircleHistoryRecord.session_id == chat_id).order_by(CircleHistoryRecord.id)).all()
            for history_row in history_rows:
                history_ids = db.scalars(
                    select(CircleHistoryParticipantRecord.user_id)
                    .where(CircleHistoryParticipantRecord.history_id == history_row.id)
                    .order_by(CircleHistoryParticipantRecord.position)
                ).all()
                history.append(
                    CircleHistory(
                        history_row.circle_hash,
                        tuple(history_ids),
                        tuple(users[user_id] for user_id in history_ids),
                        history_row.created_at,
                        history_row.label,
                        history_row.draw_date,
                    )
                )

            confirmations = {
                row.user_id: row.text
                for row in db.scalars(select(ConfirmationRecord).where(ConfirmationRecord.session_id == chat_id)).all()
            }
            blocked_pairs = [
                BlockedPair(row.user_a_id, row.user_b_id)
                for row in db.scalars(select(BlockedPairRecord).where(BlockedPairRecord.session_id == chat_id)).all()
            ]
            group = Group(chat_id, record.title or title)
            return Session(group, participants, circle, confirmations, history, record.created_at, blocked_pairs)

    def save(self, session: Session) -> None:
        with self.database.session() as db:
            record = db.get(SessionRecord, session.chat_id)
            if record is None:
                db.add(SessionRecord(chat_id=session.chat_id, title=session.group.title, created_at=session.created_at))
            else:
                record.title = session.group.title
                record.created_at = session.created_at

            all_users = {user.id: user for user in session.participants}
            for history in session.history:
                all_users.update({user.id: user for user in history.users})
            self._save_users(db, all_users.values())

            self._delete_session_children(db, session.chat_id)
            db.add_all(SessionParticipantRecord(session_id=session.chat_id, user_id=user.id) for user in session.participants)
            db.add_all(
                ConfirmationRecord(session_id=session.chat_id, user_id=user_id, text=text)
                for user_id, text in session.confirmations.items()
            )
            db.add_all(
                BlockedPairRecord(session_id=session.chat_id, user_a_id=min(pair.user_a_id, pair.user_b_id), user_b_id=max(pair.user_a_id, pair.user_b_id))
                for pair in session.blocked_pairs
            )
            if session.circle:
                db.add_all(CurrentCircleParticipantRecord(session_id=session.chat_id, position=position, user_id=user.id) for position, user in enumerate(session.circle.users))
            for history in session.history:
                history_record = CircleHistoryRecord(
                    session_id=session.chat_id,
                    circle_hash=history.circle_hash,
                    created_at=history.created_at,
                    label=history.display_label,
                    draw_date=history.draw_date,
                )
                db.add(history_record)
                db.flush()
                db.add_all(
                    CircleHistoryParticipantRecord(history_id=history_record.id, position=position, user_id=user.id)
                    for position, user in enumerate(history.users)
                )
            db.commit()

    def find_all_by_user(self, user_id: int) -> list[Session]:
        with self.database.session() as db:
            session_ids = db.scalars(
                select(SessionParticipantRecord.session_id)
                .join(SessionRecord, SessionRecord.chat_id == SessionParticipantRecord.session_id)
                .where(SessionParticipantRecord.user_id == user_id)
            ).all()
        sessions = [self.load(session_id) for session_id in session_ids]
        return [session for session in sessions if session.started]

    def find_by_user(self, user_id: int) -> Session | None:
        sessions = self.find_all_by_user(user_id)
        return sessions[0] if sessions else None

    @staticmethod
    def _load_users(db) -> dict[int, User]:
        rows = db.scalars(select(UserRecord)).all()
        messages = db.scalars(select(UserMessageRecord)).all()
        custom_messages: dict[int, dict[str, str]] = {}
        for message in messages:
            custom_messages.setdefault(message.user_id, {})[message.command] = message.text
        return {
            row.id: User(row.id, row.username, row.first_name, row.last_name, custom_messages.get(row.id, {}))
            for row in rows
        }

    @staticmethod
    def _save_users(db, users) -> None:
        for user in users:
            record = db.get(UserRecord, user.id)
            if record is None:
                db.add(UserRecord(id=user.id, username=user.username, first_name=user.first_name, last_name=user.last_name))
            else:
                record.username = user.username
                record.first_name = user.first_name
                record.last_name = user.last_name
            db.query(UserMessageRecord).filter(UserMessageRecord.user_id == user.id).delete(synchronize_session=False)
            db.add_all(UserMessageRecord(user_id=user.id, command=command, text=text) for command, text in user.custom_messages.items())

    @staticmethod
    def _delete_session_children(db, session_id: int) -> None:
        history_ids = db.scalars(select(CircleHistoryRecord.id).where(CircleHistoryRecord.session_id == session_id)).all()
        if history_ids:
            db.execute(delete(CircleHistoryParticipantRecord).where(CircleHistoryParticipantRecord.history_id.in_(history_ids)))
        db.execute(delete(CircleHistoryRecord).where(CircleHistoryRecord.session_id == session_id))
        db.execute(delete(CurrentCircleParticipantRecord).where(CurrentCircleParticipantRecord.session_id == session_id))
        db.execute(delete(SessionParticipantRecord).where(SessionParticipantRecord.session_id == session_id))
        db.execute(delete(ConfirmationRecord).where(ConfirmationRecord.session_id == session_id))
        db.execute(delete(BlockedPairRecord).where(BlockedPairRecord.session_id == session_id))


class SqlAlchemyWebAccessRepository(WebAccessRepository):
    def __init__(self, database: Database):
        self.database = database

    def create_web_group(self, title: str) -> WebGroupAccess:
        title = title.strip()
        invite_token = secrets.token_urlsafe(24)
        admin_token = secrets.token_urlsafe(32)
        with self.database.session() as db:
            existing = db.scalar(select(WebGroupRecord.id).where(func.lower(WebGroupRecord.title) == title.casefold()))
            if existing is not None:
                raise DuplicateGroupName(f'A group named "{title}" already exists.')
            record = WebGroupRecord(title=title, invite_token_hash=_hash_token(invite_token), admin_token_hash=_hash_token(admin_token))
            db.add(record)
            try:
                db.commit()
            except IntegrityError as exc:
                raise DuplicateGroupName(f'A group named "{title}" already exists.') from exc
            db.refresh(record)
            return WebGroupAccess(record.id, title, invite_token, admin_token)

    def get_web_group(self, group_id: int) -> WebGroup | None:
        with self.database.session() as db:
            record = db.get(WebGroupRecord, group_id)
            return WebGroup(record.id, record.title) if record else None

    def rotate_admin_token(self, group_id: int) -> str:
        token = secrets.token_urlsafe(32)
        with self.database.session() as db:
            record = db.get(WebGroupRecord, group_id)
            if record is None:
                raise ValueError(f"No web group exists with ID {group_id}.")
            record.admin_token_hash = _hash_token(token)
            db.commit()
        return token

    def rotate_invite_token(self, group_id: int) -> str:
        token = secrets.token_urlsafe(24)
        with self.database.session() as db:
            record = db.get(WebGroupRecord, group_id)
            if record is None:
                raise ValueError(f"No web group exists with ID {group_id}.")
            record.invite_token_hash = _hash_token(token)
            db.commit()
        return token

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
