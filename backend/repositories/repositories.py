"""Application-facing persistence contracts."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from backend.domain.models import Session


class DuplicateGroupName(ValueError):
    """Raised when a web group title is already in use."""


class SessionRepository(Protocol):
    def load(self, chat_id: int, title: str = "") -> Session: ...
    def save(self, session: Session) -> None: ...
    def find_by_user(self, user_id: int) -> Session | None: ...
    def find_all_by_user(self, user_id: int) -> list[Session]: ...


@dataclass(frozen=True)
class WebGroupAccess:
    group_id: int
    title: str
    invite_token: str
    admin_token: str


@dataclass(frozen=True)
class WebGroup:
    group_id: int
    title: str


class WebAccessRepository(Protocol):
    def create_web_group(self, title: str) -> WebGroupAccess: ...
    def get_web_group(self, group_id: int) -> WebGroup | None: ...
    def rotate_admin_token(self, group_id: int) -> str: ...
    def rotate_invite_token(self, group_id: int) -> str: ...
    def verify_group_token(self, group_id: int, token: str, kind: str) -> bool: ...
    def create_participant_token(self, group_id: int, user_id: int) -> str: ...
    def verify_participant_token(self, group_id: int, user_id: int, token: str) -> bool: ...
