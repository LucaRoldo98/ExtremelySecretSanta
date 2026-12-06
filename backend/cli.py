"""Maintenance commands for the web application."""

from __future__ import annotations

import argparse
import os
import secrets
from urllib.parse import quote

from backend.domain.models import Group, Session, User
from backend.repositories.database import Database
from backend.repositories.repositories_sqlalchemy import (
    SqlAlchemySessionRepository,
    SqlAlchemyWebAccessRepository,
)


def rotate_admin_token(group_id: int, base_url: str) -> str:
    database = Database(os.environ.get("SQLITE_FILENAME", "data/secretsanta.sqlite3"))
    repository = SqlAlchemyWebAccessRepository(database)
    token = repository.rotate_admin_token(group_id)
    return f"{base_url.rstrip('/')}/admin/{group_id}?token={quote(token)}"


def rotate_invite_token(group_id: int, base_url: str) -> str:
    database = Database(os.environ.get("SQLITE_FILENAME", "data/secretsanta.sqlite3"))
    repository = SqlAlchemyWebAccessRepository(database)
    token = repository.rotate_invite_token(group_id)
    return f"{base_url.rstrip('/')}/groups/{group_id}?token={quote(token)}"


def setup_dummy_group(
    title: str, participant_count: int, base_url: str
) -> tuple[int, str, str]:
    if participant_count < 2:
        raise ValueError("A dummy group must contain at least two participants.")

    database = Database(os.environ.get("SQLITE_FILENAME", "data/secretsanta.sqlite3"))
    web_repository = SqlAlchemyWebAccessRepository(database)
    session_repository = SqlAlchemySessionRepository(database)
    access = web_repository.create_web_group(title)

    names = tuple(f"user{index}" for index in range(participant_count))
    users = []
    used_ids: set[int] = set()
    for name in names:
        participant_id = secrets.randbelow(2**62)
        while participant_id in used_ids:
            participant_id = secrets.randbelow(2**62)
        used_ids.add(participant_id)
        users.append(User(participant_id, first_name=name))

    session = Session(Group(access.group_id, access.title), participants=users)
    session_repository.save(session)
    frontend_url = base_url.rstrip("/")
    admin_url = f"{frontend_url}/admin/{access.group_id}?token={quote(access.admin_token)}"
    invite_url = f"{frontend_url}/groups/{access.group_id}?token={quote(access.invite_token)}"
    return access.group_id, admin_url, invite_url


def inspect_assignments(group_id: int) -> str:
    database = Database(os.environ.get("SQLITE_FILENAME", "data/secretsanta.sqlite3"))
    web_repository = SqlAlchemyWebAccessRepository(database)
    session_repository = SqlAlchemySessionRepository(database)
    group = web_repository.get_web_group(group_id)
    if group is None:
        raise ValueError(f"No web group exists with ID {group_id}.")

    session = session_repository.load(group_id, group.title)
    if session.circle is None:
        raise ValueError(f'Group "{group.title}" has no active Secret Santa draw.')

    assignments = session.circle.assignments
    blocked_pairs = {pair.key for pair in session.blocked_pairs}
    pair_violations = [
        assignment
        for assignment in assignments
        if frozenset((assignment.giver_id, assignment.recipient_id)) in blocked_pairs
    ]
    reused_circle = session.circle.hash in {
        entry.circle_hash for entry in session.history[:-1]
    }
    valid = not pair_violations and not reused_circle
    users = {user.id: user for user in session.circle.users}

    lines = [
        f"Group: {group.title} (ID {group_id})",
        f"Circle hash: {session.circle.hash}",
        "Assignments:",
    ]
    lines.extend(
        f"  {users[assignment.giver_id].display_name} ({assignment.giver_id}) -> "
        f"{users[assignment.recipient_id].display_name} ({assignment.recipient_id})"
        for assignment in assignments
    )
    lines.append("Validation: PASS" if valid else "Validation: FAIL")
    if reused_circle:
        lines.append("  - This circle was already present in the session history.")
    for assignment in pair_violations:
        lines.append(
            f"  - Blocked pair violated: {assignment.giver_id} -> {assignment.recipient_id}."
        )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Secret Santa maintenance commands")
    subparsers = parser.add_subparsers(dest="command", required=True)

    rotate = subparsers.add_parser(
        "rotate-admin-token",
        help="invalidate the current admin token and print a new admin URL",
    )
    rotate.add_argument("group_id", type=int, help="web group ID")
    rotate.add_argument(
        "--base-url",
        default=os.environ.get("WEB_BASE_URL", "http://localhost:5173"),
        help="frontend base URL used in the printed link",
    )
    invite = subparsers.add_parser(
        "rotate-invite-token",
        help="invalidate the current invite token and print a new invite URL",
    )
    invite.add_argument("group_id", type=int, help="web group ID")
    invite.add_argument(
        "--base-url",
        default=os.environ.get("WEB_BASE_URL", "http://localhost:5173"),
        help="frontend base URL used in the printed link",
    )
    dummy = subparsers.add_parser(
        "setup-dummy-group",
        help="create an open test group with dummy participants",
    )
    dummy.add_argument("title", help="name for the dummy group")
    dummy.add_argument(
        "participant_count",
        type=int,
        help="number of dummy participants to create (at least 2)",
    )
    dummy.add_argument(
        "--base-url",
        default=os.environ.get("WEB_BASE_URL", "http://localhost:5173"),
        help="frontend base URL used in the printed links",
    )
    inspect = subparsers.add_parser(
        "show-assignments",
        help="print and validate the current assignment circle",
    )
    inspect.add_argument("group_id", type=int, help="web group ID")
    return parser


def main() -> None:
    arguments = build_parser().parse_args()
    if arguments.command == "rotate-admin-token":
        try:
            url = rotate_admin_token(arguments.group_id, arguments.base_url)
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
        print("New admin URL (save it; the token is not stored in plaintext):")
        print(url)
    elif arguments.command == "rotate-invite-token":
        try:
            url = rotate_invite_token(arguments.group_id, arguments.base_url)
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
        print("New invite URL (the previous invite URL is now invalid):")
        print(url)
    elif arguments.command == "setup-dummy-group":
        try:
            group_id, admin_url, invite_url = setup_dummy_group(
                arguments.title, arguments.participant_count, arguments.base_url
            )
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
        print(
            f"Created dummy group {group_id} with participants: "
            f"{', '.join(f'user{index}' for index in range(arguments.participant_count))}"
        )
        print("Admin URL:")
        print(admin_url)
        print("Invite URL:")
        print(invite_url)
    elif arguments.command == "show-assignments":
        try:
            print(inspect_assignments(arguments.group_id))
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc


if __name__ == "__main__":
    main()
