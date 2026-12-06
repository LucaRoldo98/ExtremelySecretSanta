from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.adapters.web import web_app
from backend.application.service import SecretSantaService
from backend.repositories.database import Database
from backend.repositories.repositories_sqlalchemy import (
    SqlAlchemySessionRepository,
    SqlAlchemyWebAccessRepository,
)


@pytest.fixture
def client(tmp_path, monkeypatch):
    database = Database(str(tmp_path / "web.sqlite3"))
    database.create_tables()
    sessions = SqlAlchemySessionRepository(database)
    web_access = SqlAlchemyWebAccessRepository(database)

    monkeypatch.setattr(web_app, "database", database)
    monkeypatch.setattr(web_app, "sessions", sessions)
    monkeypatch.setattr(web_app, "web_access", web_access)
    monkeypatch.setattr(web_app, "service", SecretSantaService(sessions))

    with TestClient(web_app.app) as test_client:
        yield test_client


def create_group(client: TestClient, title: str = "Friends") -> dict:
    response = client.post("/api/groups", json={"title": title})
    assert response.status_code == 200
    return response.json()


def join_group(client: TestClient, group: dict, name: str) -> dict:
    response = client.post(
        f"/api/groups/{group['group_id']}/join",
        json={"invite_token": group["invite_token"], "name": name},
    )
    assert response.status_code == 200
    return response.json()


def test_create_group_and_reject_duplicate_name(client: TestClient):
    created = create_group(client, "Christmas Friends")

    assert created["title"] == "Christmas Friends"
    assert created["invite_token"]
    assert created["admin_token"]

    duplicate = client.post("/api/groups", json={"title": " christmas friends "})

    assert duplicate.status_code == 409
    assert "already exists" in duplicate.json()["detail"]


def test_join_group_and_read_admin_participants(client: TestClient):
    group = create_group(client)
    alice = join_group(client, group, "Alice")
    bob = join_group(client, group, "Bob")

    response = client.get(
        f"/api/groups/{group['group_id']}/admin",
        params={"admin_token": group["admin_token"]},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "open"
    assert sorted(response.json()["participants"], key=lambda item: item["name"]) == sorted(
        [
            {"id": alice["participant_id"], "name": "Alice"},
            {"id": bob["participant_id"], "name": "Bob"},
        ],
        key=lambda item: item["name"],
    )


def test_block_pair_is_visible_and_applies_to_the_draw(client: TestClient):
    group = create_group(client)
    participants = [join_group(client, group, name) for name in ("Alice", "Bob", "Cara", "Drew")]
    alice_id = participants[0]["participant_id"]
    bob_id = participants[1]["participant_id"]

    blocked = client.post(
        f"/api/groups/{group['group_id']}/block-pair",
        json={
            "admin_token": group["admin_token"],
            "user_a_id": alice_id,
            "user_b_id": bob_id,
        },
    )

    assert blocked.status_code == 200
    assert blocked.json() == {
        "status": "blocked",
        "message": "The pair was blocked successfully.",
    }

    admin = client.get(
        f"/api/groups/{group['group_id']}/admin",
        params={"admin_token": group["admin_token"]},
    )
    assert sorted(admin.json()["blocked_pairs"][0]) == sorted([alice_id, bob_id])

    started = client.post(
        f"/api/groups/{group['group_id']}/start",
        json={"admin_token": group["admin_token"]},
    )
    assert started.status_code == 200
    assert started.json() == {"status": "active", "participant_count": 4}

    assignments = {}
    for participant in participants:
        assignment = client.get(
            f"/api/groups/{group['group_id']}/assignment",
            params={
                "participant_id": participant["participant_id"],
                "participant_token": participant["participant_token"],
            },
        )
        assert assignment.status_code == 200
        assignments[participant["name"]] = assignment.json()["recipient"]

    assert not (
        assignments["Alice"] == "Bob" and assignments["Bob"] == "Alice"
    )


def test_block_circle_requires_all_participants_and_prevents_that_circle(client: TestClient):
    group = create_group(client)
    participants = [join_group(client, group, name) for name in ("Alice", "Bob", "Cara", "Drew")]
    participant_ids = [participant["participant_id"] for participant in participants]

    incomplete = client.post(
        f"/api/groups/{group['group_id']}/block-circle",
        json={"admin_token": group["admin_token"], "user_ids": participant_ids[:-1]},
    )
    assert incomplete.status_code == 400

    blocked = client.post(
        f"/api/groups/{group['group_id']}/block-circle",
        json={"admin_token": group["admin_token"], "user_ids": participant_ids},
    )
    assert blocked.status_code == 200
    assert blocked.json() == {
        "status": "blocked",
        "message": "The circle was added to the blocked history.",
    }

    started = client.post(
        f"/api/groups/{group['group_id']}/start",
        json={"admin_token": group["admin_token"]},
    )
    assert started.status_code == 200

    assignments = {}
    for participant in participants:
        assignment = client.get(
            f"/api/groups/{group['group_id']}/assignment",
            params={
                "participant_id": participant["participant_id"],
                "participant_token": participant["participant_token"],
            },
        )
        assignments[participant["participant_id"]] = assignment.json()["recipient"]

    blocked_circle = dict(zip(participant_ids, participant_ids[1:] + participant_ids[:1]))
    recipient_names = {participant["name"]: participant["participant_id"] for participant in participants}
    actual_circle = {
        participant_id: recipient_names[recipient]
        for participant_id, recipient in assignments.items()
    }
    assert actual_circle != blocked_circle


def test_admin_and_participant_tokens_are_required(client: TestClient):
    group = create_group(client)
    participant = join_group(client, group, "Alice")

    no_admin_access = client.get(
        f"/api/groups/{group['group_id']}/admin",
        params={"admin_token": "wrong-token"},
    )
    no_participant_access = client.get(
        f"/api/groups/{group['group_id']}/assignment",
        params={
            "participant_id": participant["participant_id"],
            "participant_token": "wrong-token",
        },
    )

    assert no_admin_access.status_code == 403
    assert no_participant_access.status_code == 403


def test_admin_can_remove_open_participant_for_rejoin(client: TestClient):
    group = create_group(client)
    participant = join_group(client, group, "Alice")

    removed = client.request(
        "DELETE",
        f"/api/groups/{group['group_id']}/participants/{participant['participant_id']}",
        json={"admin_token": group["admin_token"]},
    )

    assert removed.status_code == 200
    admin = client.get(
        f"/api/groups/{group['group_id']}/admin",
        params={"admin_token": group["admin_token"]},
    )
    assert admin.json()["participants"] == []


def test_admin_cannot_remove_participant_after_draw_starts(client: TestClient):
    group = create_group(client)
    participants = [join_group(client, group, name) for name in ("Alice", "Bob")]
    started = client.post(
        f"/api/groups/{group['group_id']}/start",
        json={"admin_token": group["admin_token"]},
    )
    assert started.status_code == 200

    removed = client.request(
        "DELETE",
        f"/api/groups/{group['group_id']}/participants/{participants[0]['participant_id']}",
        json={"admin_token": group["admin_token"]},
    )

    assert removed.status_code == 409


def test_admin_can_rotate_invite_token(client: TestClient):
    group = create_group(client)

    rotated = client.post(
        f"/api/groups/{group['group_id']}/invite-token",
        json={"admin_token": group["admin_token"]},
    )

    assert rotated.status_code == 200
    new_invite_token = rotated.json()["invite_token"]
    assert new_invite_token != group["invite_token"]
    assert client.get(
        f"/api/groups/{group['group_id']}",
        params={"invite_token": group["invite_token"]},
    ).status_code == 403
    assert client.get(
        f"/api/groups/{group['group_id']}",
        params={"invite_token": new_invite_token},
    ).status_code == 200


def test_admin_can_unblock_pair_before_draw(client: TestClient):
    group = create_group(client)
    participants = [join_group(client, group, name) for name in ("Alice", "Bob", "Cara")]
    first_id = participants[0]["participant_id"]
    second_id = participants[1]["participant_id"]

    blocked = client.post(
        f"/api/groups/{group['group_id']}/block-pair",
        json={
            "admin_token": group["admin_token"],
            "user_a_id": first_id,
            "user_b_id": second_id,
        },
    )
    assert blocked.status_code == 200

    unblocked = client.request(
        "DELETE",
        f"/api/groups/{group['group_id']}/block-pair/{first_id}/{second_id}",
        json={"admin_token": group["admin_token"]},
    )
    assert unblocked.status_code == 200

    admin = client.get(
        f"/api/groups/{group['group_id']}/admin",
        params={"admin_token": group["admin_token"]},
    )
    assert admin.json()["blocked_pairs"] == []


def test_blocking_same_pair_twice_returns_already_blocked(client: TestClient):
    group = create_group(client)
    participants = [join_group(client, group, name) for name in ("Alice", "Bob", "Cara")]
    pair = {
        "admin_token": group["admin_token"],
        "user_a_id": participants[0]["participant_id"],
        "user_b_id": participants[1]["participant_id"],
    }

    first = client.post(f"/api/groups/{group['group_id']}/block-pair", json=pair)
    second = client.post(f"/api/groups/{group['group_id']}/block-pair", json=pair)

    assert first.json() == {
        "status": "blocked",
        "message": "The pair was blocked successfully.",
    }
    assert second.json() == {
        "status": "already_blocked",
        "message": "That pair was already blocked.",
    }


def test_blocking_same_circle_twice_returns_already_blocked(client: TestClient):
    group = create_group(client)
    participants = [join_group(client, group, name) for name in ("Alice", "Bob", "Cara")]
    circle = [participant["participant_id"] for participant in participants]
    request = {
        "admin_token": group["admin_token"],
        "user_ids": circle,
        "label": "Secret Santa 24, 12, 25",
        "draw_date": "2025-12-24",
    }

    first = client.post(f"/api/groups/{group['group_id']}/block-circle", json=request)
    second = client.post(f"/api/groups/{group['group_id']}/block-circle", json=request)

    assert first.json() == {
        "status": "blocked",
        "message": "The circle was added to the blocked history.",
    }
    assert second.json() == {
        "status": "already_blocked",
        "message": "That circle was already blocked.",
    }


def test_admin_can_unblock_circle_before_draw(client: TestClient):
    group = create_group(client)
    participants = [join_group(client, group, name) for name in ("Alice", "Bob", "Cara")]
    circle = [participant["participant_id"] for participant in participants]

    blocked = client.post(
        f"/api/groups/{group['group_id']}/block-circle",
        json={"admin_token": group["admin_token"], "user_ids": circle},
    )
    assert blocked.status_code == 200
    admin = client.get(
        f"/api/groups/{group['group_id']}/admin",
        params={"admin_token": group["admin_token"]},
    )
    circle_hash = admin.json()["blocked_circles"][0]["circle_hash"]

    unblocked = client.request(
        "DELETE",
        f"/api/groups/{group['group_id']}/block-circle/{circle_hash}",
        json={"admin_token": group["admin_token"]},
    )

    assert unblocked.json() == {
        "status": "unblocked",
        "message": "The blocked circle has been removed.",
    }
