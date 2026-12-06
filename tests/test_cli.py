from __future__ import annotations

import random
import sys

import pytest

from backend import cli
from backend.domain.models import Group, Session, User
from backend.repositories.database import Database
from backend.repositories.repositories_sqlalchemy import (
    SqlAlchemySessionRepository,
    SqlAlchemyWebAccessRepository,
)


@pytest.fixture
def web_repository(tmp_path, monkeypatch):
    database_path = tmp_path / "web.sqlite3"
    database = Database(str(database_path))
    database.create_tables()
    monkeypatch.setenv("SQLITE_FILENAME", str(database_path))
    return SqlAlchemyWebAccessRepository(database)


def test_rotate_admin_token_command_replaces_old_token(
    web_repository, monkeypatch, capsys
):
    access = web_repository.create_web_group("Christmas Friends")
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "secret-santa-cli",
            "rotate-admin-token",
            str(access.group_id),
            "--base-url",
            "https://santa.example.com/",
        ],
    )

    cli.main()

    output = capsys.readouterr().out
    new_url = output.splitlines()[-1]
    new_token = new_url.split("token=", maxsplit=1)[1]

    assert new_url.startswith(
        f"https://santa.example.com/admin/{access.group_id}?token="
    )
    assert new_token != access.admin_token
    assert not web_repository.verify_group_token(
        access.group_id, access.admin_token, "admin"
    )
    assert web_repository.verify_group_token(access.group_id, new_token, "admin")


def test_rotate_admin_token_command_rejects_unknown_group(
    web_repository, monkeypatch
):
    monkeypatch.setattr(
        sys,
        "argv",
        ["secret-santa-cli", "rotate-admin-token", "999"],
    )

    with pytest.raises(SystemExit, match="No web group exists with ID 999"):
        cli.main()


def test_rotate_invite_token_command_replaces_old_token(
    web_repository, monkeypatch, capsys
):
    access = web_repository.create_web_group("Christmas Friends")
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "secret-santa-cli",
            "rotate-invite-token",
            str(access.group_id),
            "--base-url",
            "https://santa.example.com",
        ],
    )

    cli.main()

    output = capsys.readouterr().out
    new_token = output.splitlines()[-1].split("token=", maxsplit=1)[1]
    assert not web_repository.verify_group_token(
        access.group_id, access.invite_token, "invite"
    )
    assert web_repository.verify_group_token(access.group_id, new_token, "invite")


def test_show_assignments_command_prints_and_validates_circle(
    web_repository, monkeypatch, capsys
):
    access = web_repository.create_web_group("Christmas Friends")
    sessions = SqlAlchemySessionRepository(web_repository.database)
    session = Session(Group(access.group_id, access.title))
    session.participants.extend(
        [
            User(1, username="alice"),
            User(2, username="bob"),
            User(3, username="cara"),
        ]
    )
    session.start(random.Random(4))
    sessions.save(session)
    monkeypatch.setattr(
        sys,
        "argv",
        ["secret-santa-cli", "show-assignments", str(access.group_id)],
    )

    cli.main()

    output = capsys.readouterr().out
    assert "Group: Christmas Friends" in output
    assert "Assignments:" in output
    assert "alice" in output
    assert "bob" in output
    assert "cara" in output
    assert "Validation: PASS" in output


def test_setup_dummy_group_command_creates_open_group(
    web_repository, monkeypatch, capsys
):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "secret-santa-cli",
            "setup-dummy-group",
            "UI Test Group",
            "6",
            "--base-url",
            "https://santa.example.com",
        ],
    )

    cli.main()

    output = capsys.readouterr().out
    assert "Created dummy group" in output
    assert "user0, user1, user2, user3, user4, user5" in output
    assert "https://santa.example.com/admin/" in output
    assert "https://santa.example.com/groups/" in output
