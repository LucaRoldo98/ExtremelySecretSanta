"""Pure Secret Santa domain model and rules."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
import hashlib
import random
from typing import Iterable


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class User:
    id: int
    username: str | None = None
    first_name: str = ""
    last_name: str | None = None
    custom_messages: dict[str, str] = field(default_factory=dict, compare=False)

    @property
    def display_name(self) -> str:
        return self.username or " ".join(part for part in (self.first_name, self.last_name) if part)

    def additional_text(self, command: str) -> str:
        return self.custom_messages.get(command, "")

    def to_dict(self) -> dict:
        return {"id": self.id, "username": self.username, "first_name": self.first_name, "last_name": self.last_name, "custom_messages": self.custom_messages}

    @classmethod
    def from_dict(cls, data: dict) -> "User":
        return cls(int(data["id"]), data.get("username"), data.get("first_name", ""), data.get("last_name"), dict(data.get("custom_messages", {})))


@dataclass(frozen=True)
class Group:
    id: int
    title: str = ""

    def to_dict(self) -> dict:
        return {"id": self.id, "title": self.title}


class SessionStatus(str, Enum):
    OPEN = "open"
    ACTIVE = "active"


@dataclass(frozen=True)
class Assignment:
    giver_id: int
    recipient_id: int


@dataclass(frozen=True)
class BlockedPair:
    user_a_id: int
    user_b_id: int

    @property
    def key(self) -> frozenset[int]:
        return frozenset((self.user_a_id, self.user_b_id))

    def to_dict(self) -> list[int]:
        return [self.user_a_id, self.user_b_id]


@dataclass(frozen=True)
class Circle:
    users: tuple[User, ...]

    @property
    def assignments(self) -> tuple[Assignment, ...]:
        return tuple(Assignment(user.id, self.users[(index + 1) % len(self.users)].id) for index, user in enumerate(self.users))

    @property
    def assignment_map(self) -> dict[int, int]:
        return {assignment.giver_id: assignment.recipient_id for assignment in self.assignments}

    def canonical_order(self) -> tuple[int, ...]:
        ids = tuple(user.id for user in self.users)
        return min(ids[index:] + ids[:index] for index in range(len(ids)))

    @property
    def hash(self) -> str:
        canonical = ":".join(str(user_id) for user_id in self.canonical_order())
        return hashlib.sha256(canonical.encode()).hexdigest()


@dataclass(frozen=True)
class CircleHistory:
    circle_hash: str
    participant_ids: tuple[int, ...]
    users: tuple[User, ...] = ()
    created_at: str = field(default_factory=now)
    label: str = ""
    draw_date: str | None = None

    @property
    def display_label(self) -> str:
        if self.label:
            return self.label
        date_value = self.draw_date or self.created_at
        try:
            date = datetime.fromisoformat(date_value).date()
            return f"Secret Santa {date.strftime('%d, %m, %y')}"
        except ValueError:
            return "Secret Santa"

    def to_dict(self) -> dict:
        return {"hash": self.circle_hash, "participant_ids": list(self.participant_ids), "users": [user.to_dict() for user in self.users], "created_at": self.created_at, "label": self.display_label, "draw_date": self.draw_date}


class CircleAlreadySeen(Exception):
    pass


def create_new_circle(users: Iterable[User], previous_hashes: set[str], rng: random.Random | None = None, blocked_pairs: Iterable[BlockedPair] = ()) -> Circle:
    users = tuple(users)
    if len(users) < 2:
        raise ValueError("At least two participants must join before the draw can start.")
    rng = rng or random.SystemRandom()
    blocked_keys = {pair.key for pair in blocked_pairs}
    for _ in range(max(100, len(users) * len(users) * 10)):
        circle = Circle(tuple(rng.sample(users, len(users))))
        if circle.hash not in previous_hashes and not any(frozenset((assignment.giver_id, assignment.recipient_id)) in blocked_keys for assignment in circle.assignments):
            return circle
    raise CircleAlreadySeen("All attempted Secret Santa circles have already been used.")


@dataclass
class Session:
    group: Group
    participants: list[User] = field(default_factory=list)
    circle: Circle | None = None
    confirmations: dict[int, str] = field(default_factory=dict)
    history: list[CircleHistory] = field(default_factory=list)
    created_at: str = field(default_factory=now)
    blocked_pairs: list[BlockedPair] = field(default_factory=list)

    @property
    def chat_id(self) -> int:
        return self.group.id

    @property
    def status(self) -> SessionStatus:
        return SessionStatus.ACTIVE if self.circle else SessionStatus.OPEN

    @property
    def started(self) -> bool:
        return self.circle is not None

    def join(self, user: User) -> None:
        if self.started:
            raise RuntimeError("The Secret Santa draw has already started.")
        if user.id not in {participant.id for participant in self.participants}:
            self.participants.append(user)

    def remove_participant(self, user_id: int) -> None:
        if self.started:
            raise RuntimeError("Participants cannot be removed after the draw has started.")
        if user_id not in {participant.id for participant in self.participants}:
            raise ValueError("The participant does not belong to this session.")
        self.participants = [participant for participant in self.participants if participant.id != user_id]
        self.blocked_pairs = [
            pair
            for pair in self.blocked_pairs
            if user_id not in {pair.user_a_id, pair.user_b_id}
        ]
        self.confirmations.pop(user_id, None)

    def start(self, rng: random.Random | None = None) -> Circle:
        if self.started:
            raise RuntimeError("This Secret Santa session has already started.")
        circle = create_new_circle(self.participants, {entry.circle_hash for entry in self.history}, rng, self.blocked_pairs)
        self.circle = circle
        self.history.append(CircleHistory(circle.hash, tuple(user.id for user in circle.users), circle.users))
        return circle

    def block_circle(self, users: Iterable[User], label: str | None = None, draw_date: str | None = None) -> CircleHistory:
        if self.started:
            raise RuntimeError("The Secret Santa draw has already started.")
        users = tuple(users)
        circle = Circle(users)
        if len(users) < 2 or len(users) != len(self.participants) or {user.id for user in users} != {user.id for user in self.participants}:
            raise ValueError("The blocked circle must contain every current participant exactly once.")
        if circle.hash not in {entry.circle_hash for entry in self.history}:
            created_at = now()
            entry = CircleHistory(
                circle.hash,
                tuple(user.id for user in users),
                users,
                created_at,
                label.strip() if label and label.strip() else "",
                draw_date,
            )
            self.history.append(entry)
            return entry
        return next(entry for entry in self.history if entry.circle_hash == circle.hash)

    def unblock_circle(self, circle_hash: str) -> None:
        if self.started:
            raise RuntimeError("Blocked circles cannot be changed after the draw has started.")
        if circle_hash not in {entry.circle_hash for entry in self.history}:
            raise ValueError("The blocked circle does not exist.")
        self.history = [
            entry for entry in self.history if entry.circle_hash != circle_hash
        ]

    def block_pair(self, user_a: User, user_b: User) -> BlockedPair:
        if self.started:
            raise RuntimeError("The Secret Santa draw has already started.")
        participant_ids = {user.id for user in self.participants}
        if user_a.id == user_b.id or user_a.id not in participant_ids or user_b.id not in participant_ids:
            raise ValueError("Both blocked users must be different registered participants.")
        pair = BlockedPair(user_a.id, user_b.id)
        if pair.key not in {existing.key for existing in self.blocked_pairs}:
            self.blocked_pairs.append(pair)
        return pair

    def unblock_pair(self, user_a_id: int, user_b_id: int) -> None:
        if self.started:
            raise RuntimeError("Blocked pairs cannot be changed after the draw has started.")
        pair_key = frozenset((user_a_id, user_b_id))
        if pair_key not in {pair.key for pair in self.blocked_pairs}:
            raise ValueError("The blocked pair does not exist.")
        self.blocked_pairs = [pair for pair in self.blocked_pairs if pair.key != pair_key]

    def new_session(self) -> "Session":
        # Carry the previous roster forward; members can still use /join to add
        # themselves before the administrator starts the next draw.
        return Session(self.group, participants=list(self.participants), history=list(self.history), blocked_pairs=list(self.blocked_pairs))
