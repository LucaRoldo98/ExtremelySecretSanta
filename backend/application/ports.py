"""Application ports. Adapters implement these interfaces."""

from __future__ import annotations

from typing import Protocol

from backend.domain.models import User


class MessageSender(Protocol):
    async def send_private_text(self, user: User, text: str) -> None: ...


class ParticipantProvider(Protocol):
    async def get_participants(self, chat_id: int) -> list[User]: ...
