"""SQLite adapters used by the web application."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import hmac
import json
from pathlib import Path
import secrets
import sqlite3
from threading import Lock

from domain import Group, Session, User
from session_codec import session_from_dict, session_to_dict


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class WebGroupAccess:
    group_id: int
    title: str
    invite_token: str
    admin_token: str


class SQLiteStore:
    """One SQLite adapter for sessions, web groups, and participant access."""

    def __init__(self, filename: str = "data/secretsanta.sqlite3"):
        self.filename = filename
        Path(filename).parent.mkdir(parents=True, exist_ok=True)
        self._lock = Lock()
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.filename, timeout=30)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._lock, self._connect() as connection:
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS sessions (
                    chat_id INTEGER PRIMARY KEY,
                    payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS web_groups (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    invite_token_hash TEXT NOT NULL UNIQUE,
                    admin_token_hash TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS participant_tokens (
                    group_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    token_hash TEXT NOT NULL UNIQUE,
                    PRIMARY KEY (group_id, user_id),
                    FOREIGN KEY (group_id) REFERENCES web_groups(id)
                );
            """)

    def load(self, chat_id: int, title: str = "") -> Session:
        with self._lock, self._connect() as connection:
            row = connection.execute("SELECT payload FROM sessions WHERE chat_id = ?", (chat_id,)).fetchone()
        if not row:
            return Session(Group(chat_id, title))
        return session_from_dict(chat_id, json.loads(row["payload"]), title)

    def save(self, session: Session) -> None:
        payload = json.dumps(session_to_dict(session), ensure_ascii=False)
        with self._lock, self._connect() as connection:
            connection.execute("INSERT INTO sessions(chat_id, payload) VALUES (?, ?) ON CONFLICT(chat_id) DO UPDATE SET payload = excluded.payload", (session.chat_id, payload))

    def find_by_user(self, user_id: int) -> Session | None:
        sessions = self.find_all_by_user(user_id)
        return sessions[0] if sessions else None

    def find_all_by_user(self, user_id: int) -> list[Session]:
        with self._lock, self._connect() as connection:
            rows = connection.execute("SELECT chat_id, payload FROM sessions").fetchall()
        sessions = []
        for row in rows:
            session = session_from_dict(row["chat_id"], json.loads(row["payload"]))
            if session.started and any(user.id == user_id for user in session.participants):
                sessions.append(session)
        return sessions

    def create_web_group(self, title: str) -> WebGroupAccess:
        invite_token = secrets.token_urlsafe(24)
        admin_token = secrets.token_urlsafe(32)
        with self._lock, self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO web_groups(title, invite_token_hash, admin_token_hash, created_at) VALUES (?, ?, ?, ?)",
                (title, _hash_token(invite_token), _hash_token(admin_token), datetime.now(timezone.utc).isoformat()),
            )
            group_id = cursor.lastrowid
        return WebGroupAccess(group_id, title, invite_token, admin_token)

    def get_web_group(self, group_id: int) -> sqlite3.Row | None:
        with self._lock, self._connect() as connection:
            return connection.execute("SELECT * FROM web_groups WHERE id = ?", (group_id,)).fetchone()

    def verify_group_token(self, group_id: int, token: str, kind: str) -> bool:
        row = self.get_web_group(group_id)
        if not row or kind not in {"invite", "admin"}:
            return False
        expected = row[f"{kind}_token_hash"]
        return hmac.compare_digest(expected, _hash_token(token))

    def create_participant_token(self, group_id: int, user_id: int) -> str:
        token = secrets.token_urlsafe(32)
        with self._lock, self._connect() as connection:
            connection.execute("INSERT OR REPLACE INTO participant_tokens(group_id, user_id, token_hash) VALUES (?, ?, ?)", (group_id, user_id, _hash_token(token)))
        return token

    def verify_participant_token(self, group_id: int, user_id: int, token: str) -> bool:
        with self._lock, self._connect() as connection:
            row = connection.execute("SELECT token_hash FROM participant_tokens WHERE group_id = ? AND user_id = ?", (group_id, user_id)).fetchone()
        return bool(row and hmac.compare_digest(row["token_hash"], _hash_token(token)))
