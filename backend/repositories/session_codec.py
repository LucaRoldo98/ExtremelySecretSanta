"""Serialization boundary for domain sessions."""

from backend.domain.models import BlockedPair, Circle, CircleHistory, Group, Session, User


def session_from_dict(chat_id: int, raw: dict, title: str = "") -> Session:
    participants = [User.from_dict(user) for user in raw.get("participants", [])]
    by_id = {user.id: user for user in participants}
    assignments = {int(key): int(value) for key, value in raw.get("assignments", {}).items()}
    order: list[int] = []
    if assignments:
        first = next(iter(assignments))
        order = [first]
        while assignments[order[-1]] != first:
            order.append(assignments[order[-1]])
    circle = Circle(tuple(by_id[user_id] for user_id in order)) if order else None
    history = [
        CircleHistory(
            item["hash"],
            tuple(item.get("participant_ids", [])),
            tuple(User.from_dict(user) for user in item.get("users", [])),
            item.get("created_at", ""),
            item.get("label", ""),
            item.get("draw_date"),
        )
        for item in raw.get("history", [])
    ]
    history += [
        CircleHistory(value, tuple(), ())
        for value in raw.get("previous_circle_hashes", [])
        if value not in {item.circle_hash for item in history}
    ]
    blocked_pairs = [
        BlockedPair(int(pair[0]), int(pair[1]))
        for pair in raw.get("blocked_pairs", [])
        if len(pair) == 2
    ]
    return Session(
        Group(chat_id, raw.get("group", {}).get("title", title)),
        participants,
        circle,
        {int(key): value for key, value in raw.get("confirmations", {}).items()},
        history,
        raw.get("created_at", ""),
        blocked_pairs,
    )


def session_to_dict(session: Session, show_circle: bool = False) -> dict:
    raw = {
        "group": session.group.to_dict(),
        "status": session.status.value,
        "participants": [user.to_dict() for user in session.participants],
        "assignments": {
            str(item.giver_id): item.recipient_id
            for item in session.circle.assignments
        } if session.circle else {},
        "confirmations": {str(key): value for key, value in session.confirmations.items()},
        "history": [entry.to_dict() for entry in session.history],
        "created_at": session.created_at,
        "blocked_pairs": [pair.to_dict() for pair in session.blocked_pairs],
    }
    if show_circle and session.circle:
        raw["showCircle"] = [user.id for user in session.circle.users]
    return raw
