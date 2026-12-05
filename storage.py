"""Persistence and configuration adapters."""

from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
from typing import Protocol

from domain import Group, Session
from session_codec import session_from_dict, session_to_dict


class SessionRepository(Protocol):
    def load(self, chat_id: int, title: str = "") -> Session: ...
    def save(self, session: Session) -> None: ...
    def find_by_user(self, user_id: int) -> Session | None: ...


class JsonSessionStore:
    def __init__(self, filename: str = "assignments.json", show_circle: bool = False):
        self.path = Path(filename)
        self.show_circle = show_circle
        self._ensure_file()

    def set_show_circle(self, enabled: bool) -> None:
        self.show_circle = enabled

    def load(self, chat_id: int, title: str = "") -> Session:
        raw = self._read().get("sessions", {}).get(str(chat_id))
        if not raw:
            return Session(Group(chat_id, title))
        return session_from_dict(chat_id, raw, title)

    def save(self, session: Session) -> None:
        data = self._read()
        raw = session_to_dict(session, self.show_circle)
        data.setdefault("version", 2)
        data.setdefault("sessions", {})[str(session.chat_id)] = raw
        self.path.parent.mkdir(parents=True, exist_ok=True)
        content = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=self.path.parent, delete=False) as temporary:
            temporary.write(content)
            temporary_path = Path(temporary.name)
        os.chmod(temporary_path, 0o600)
        temporary_path.replace(self.path)

    def find_by_user(self, user_id: int) -> Session | None:
        sessions = self.find_all_by_user(user_id)
        return sessions[0] if sessions else None

    def find_all_by_user(self, user_id: int) -> list[Session]:
        sessions = []
        for chat_id, raw in self._read().get("sessions", {}).items():
            if any(int(user.get("id")) == user_id for user in raw.get("participants", [])):
                session = self.load(int(chat_id))
                if session.started:
                    sessions.append(session)
        return sessions

    def _read(self) -> dict:
        if not self.path.exists():
            return {"version": 2, "sessions": {}}
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            raise RuntimeError(f"Could not read {self.path}: {exc}") from exc

    def _ensure_file(self) -> None:
        if self.path.exists():
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with self.path.open("x", encoding="utf-8") as file:
                json.dump({"version": 2, "sessions": {}}, file, indent=2)
                file.write("\n")
            os.chmod(self.path, 0o600)
        except FileExistsError:
            # Another process created it between exists() and open().
            pass
