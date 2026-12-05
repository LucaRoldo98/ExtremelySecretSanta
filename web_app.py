"""FastAPI adapter for the Secret Santa application."""

from __future__ import annotations

import os
import secrets

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from domain import CircleAlreadySeen, User
from service import SecretSantaService
from web_storage import SQLiteStore


class CreateGroupRequest(BaseModel):
    title: str = Field(min_length=1, max_length=100)


class JoinRequest(BaseModel):
    invite_token: str
    name: str = Field(min_length=1, max_length=100)


class AdminRequest(BaseModel):
    admin_token: str


class PairRequest(AdminRequest):
    user_a_id: int
    user_b_id: int


database = SQLiteStore(os.environ.get("SQLITE_FILENAME", "data/secretsanta.sqlite3"))
service = SecretSantaService(database)
app = FastAPI(title="Secret Santa")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(","),
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


def group_or_404(group_id: int):
    group = database.get_web_group(group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    return group


def require_token(group_id: int, token: str, kind: str) -> None:
    group_or_404(group_id)
    if not database.verify_group_token(group_id, token, kind):
        raise HTTPException(status_code=403, detail=f"Invalid {kind} token")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/api/groups")
def create_group(request: CreateGroupRequest) -> dict:
    access = database.create_web_group(request.title.strip())
    return {
        "group_id": access.group_id,
        "title": access.title,
        "invite_token": access.invite_token,
        "admin_token": access.admin_token,
    }


@app.get("/api/groups/{group_id}")
def get_group(group_id: int, invite_token: str = Query(...)) -> dict:
    require_token(group_id, invite_token, "invite")
    session = service.get_session(group_id, group_or_404(group_id)["title"])
    return {
        "group_id": group_id,
        "title": session.group.title,
        "status": session.status.value,
        "participants": [{"id": user.id, "name": user.display_name} for user in session.participants],
    }


@app.post("/api/groups/{group_id}/join")
def join_group(group_id: int, request: JoinRequest) -> dict:
    require_token(group_id, request.invite_token, "invite")
    session = service.get_session(group_id, group_or_404(group_id)["title"])
    existing = next((user for user in session.participants if user.display_name.casefold() == request.name.strip().casefold()), None)
    if existing:
        user = existing
    else:
        participant_id = secrets.randbelow(2**62)
        while any(participant.id == participant_id for participant in session.participants):
            participant_id = secrets.randbelow(2**62)
        user = User(participant_id, first_name=request.name.strip())
        try:
            session = service.join(group_id, user, session.group.title)
        except RuntimeError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
    participant_token = database.create_participant_token(group_id, user.id)
    return {"participant_id": user.id, "participant_token": participant_token, "name": user.display_name}


@app.post("/api/groups/{group_id}/start")
def start_group(group_id: int, request: AdminRequest) -> dict:
    require_token(group_id, request.admin_token, "admin")
    try:
        session = service.start(group_id, group_or_404(group_id)["title"])
    except (CircleAlreadySeen, ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {"status": session.status.value, "participant_count": len(session.participants)}


@app.get("/api/groups/{group_id}/assignment")
def get_assignment(group_id: int, participant_id: int, participant_token: str = Query(...)) -> dict:
    group = group_or_404(group_id)
    if not database.verify_participant_token(group_id, participant_id, participant_token):
        raise HTTPException(status_code=403, detail="Invalid participant token")
    session = service.get_session(group_id, group["title"])
    if not session.started:
        raise HTTPException(status_code=409, detail="The draw has not started yet")
    recipient_id = session.circle.assignment_map.get(participant_id)
    recipient = next((user for user in session.participants if user.id == recipient_id), None)
    if recipient is None:
        raise HTTPException(status_code=404, detail="Assignment not found")
    return {"group_title": session.group.title, "recipient": recipient.display_name}


@app.get("/api/groups/{group_id}/admin")
def admin_group(group_id: int, admin_token: str = Query(...)) -> dict:
    require_token(group_id, admin_token, "admin")
    session = service.get_session(group_id, group_or_404(group_id)["title"])
    return {
        "group_id": group_id,
        "title": session.group.title,
        "status": session.status.value,
        "participants": [{"id": user.id, "name": user.display_name} for user in session.participants],
        "blocked_pairs": [pair.to_dict() for pair in session.blocked_pairs],
    }


@app.post("/api/groups/{group_id}/block-pair")
def block_pair(group_id: int, request: PairRequest) -> dict:
    require_token(group_id, request.admin_token, "admin")
    session = service.get_session(group_id, group_or_404(group_id)["title"])
    user_a = next((user for user in session.participants if user.id == request.user_a_id), None)
    user_b = next((user for user in session.participants if user.id == request.user_b_id), None)
    if user_a is None or user_b is None:
        raise HTTPException(status_code=404, detail="Both participants must exist")
    try:
        service.block_pair(group_id, user_a, user_b, session.group.title)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {"status": "blocked"}
