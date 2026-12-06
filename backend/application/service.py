"""Application use cases, independent of Telegram."""

from __future__ import annotations

from backend.adapters.telegram.commands import MessageKey
from backend.application.ports import MessageSender
from backend.domain.models import Session, User
from backend.repositories.repositories import SessionRepository


class SecretSantaService:
    def __init__(self, sessions: SessionRepository, message_sender: MessageSender | None = None):
        self.sessions = sessions
        self.message_sender = message_sender

    def get_session(self, chat_id: int, title: str = "") -> Session:
        return self.sessions.load(chat_id, title)

    def get_session_for_user(self, user_id: int) -> Session | None:
        return self.sessions.find_by_user(user_id)

    def get_sessions_for_user(self, user_id: int) -> list[Session]:
        finder = getattr(self.sessions, "find_all_by_user", None)
        return finder(user_id) if finder else ([self.sessions.find_by_user(user_id)] if self.sessions.find_by_user(user_id) else [])

    def join(self, chat_id: int, user: User, title: str = "") -> Session:
        session = self.get_session(chat_id, title)
        session.join(user)
        self.sessions.save(session)
        return session

    def remove_participant(self, chat_id: int, user_id: int, title: str = "") -> Session:
        session = self.get_session(chat_id, title)
        session.remove_participant(user_id)
        self.sessions.save(session)
        return session

    def start(self, chat_id: int, title: str = "") -> Session:
        session = self.get_session(chat_id, title)
        session.start()
        self.sessions.save(session)
        return session

    def start_new(self, chat_id: int, title: str = "") -> Session:
        session = self.get_session(chat_id, title).new_session()
        session.start()
        self.sessions.save(session)
        return session

    def block_circle(self, chat_id: int, users: list[User], title: str = "", label: str | None = None, draw_date: str | None = None) -> Session:
        session = self.get_session(chat_id, title)
        session.block_circle(users, label, draw_date)
        self.sessions.save(session)
        return session

    def unblock_circle(self, chat_id: int, circle_hash: str, title: str = "") -> Session:
        session = self.get_session(chat_id, title)
        session.unblock_circle(circle_hash)
        self.sessions.save(session)
        return session

    def block_pair(self, chat_id: int, user_a: User, user_b: User, title: str = "") -> Session:
        session = self.get_session(chat_id, title)
        session.block_pair(user_a, user_b)
        self.sessions.save(session)
        return session

    def unblock_pair(self, chat_id: int, user_a_id: int, user_b_id: int, title: str = "") -> Session:
        session = self.get_session(chat_id, title)
        session.unblock_pair(user_a_id, user_b_id)
        self.sessions.save(session)
        return session

    def update_user(self, chat_id: int, user: User) -> Session:
        session = self.get_session(chat_id)
        session.participants = [user if participant.id == user.id else participant for participant in session.participants]
        if session.circle:
            session.circle = type(session.circle)(tuple(user if participant.id == user.id else participant for participant in session.circle.users))
        self.sessions.save(session)
        return session

    def participants(self, chat_id: int, title: str = "") -> list[User]:
        return list(self.get_session(chat_id, title).participants)

    def confirm(self, chat_id: int, user_id: int, recipient_name: str) -> Session:
        session = self.get_session(chat_id)
        session.confirmations[user_id] = recipient_name
        self.sessions.save(session)
        return session

    async def deliver_assignment(self, session: Session, user_id: int) -> None:
        if self.message_sender is None:
            raise RuntimeError("No message sender was configured.")
        user = next((participant for participant in session.participants if participant.id == user_id), None)
        if user is None or session.circle is None:
            raise ValueError("User is not part of an active Secret Santa session.")
        recipient_id = session.circle.assignment_map.get(user_id)
        recipient = next((participant for participant in session.participants if participant.id == recipient_id), None)
        if recipient is None:
            raise ValueError("Could not find the assigned recipient.")
        group_context = f' for the group "{session.group.title}"' if session.group.title else ""
        extra = user.additional_text(MessageKey.GET_SECRET_SANTA.value)
        suffix = f"\n{extra}" if extra else ""
        await self.message_sender.send_private_text(user, f"Your Secret Santa assignment{group_context} is: {recipient.display_name}. 🎁{suffix}")
