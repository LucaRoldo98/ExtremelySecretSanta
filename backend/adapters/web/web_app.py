"""FastAPI adapter for the Secret Santa application."""

from __future__ import annotations

import os
import secrets

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from backend.application.service import SecretSantaService
from backend.domain.models import Circle, CircleAlreadySeen, User
from backend.models.web import (
    AdminGroupResponse,
    AdminRequest,
    AssignmentResponse,
    BlockCircleRequest,
    BlockedCircleResponse,
    CreateGroupRequest,
    CreateGroupResponse,
    GroupResponse,
    InviteTokenResponse,
    JoinRequest,
    PairRequest,
    ParticipantAccessResponse,
    StartGroupResponse,
    StatusResponse,
)
from backend.repositories.database import Database
from backend.repositories.repositories import DuplicateGroupName
from backend.repositories.repositories_sqlalchemy import (
    SqlAlchemySessionRepository,
    SqlAlchemyWebAccessRepository,
)

database = Database(os.environ.get("SQLITE_FILENAME", "data/secretsanta.sqlite3"))
sessions = SqlAlchemySessionRepository(database)
web_access = SqlAlchemyWebAccessRepository(database)
service = SecretSantaService(sessions)
app = FastAPI(title="Secret Santa")


def configured_cors_origins() -> list[str]:
    configured = os.environ.get(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    )
    return [origin.strip().rstrip("/") for origin in configured.split(",") if origin.strip()]


app.add_middleware(
    CORSMiddleware,
    allow_origins=configured_cors_origins(),
    allow_credentials=True,
    allow_methods=["DELETE", "GET", "POST"],
    allow_headers=["*"],
)


def group_or_404(group_id: int):
    group = web_access.get_web_group(group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    return group


def require_token(group_id: int, token: str, kind: str) -> None:
    group_or_404(group_id)
    if not web_access.verify_group_token(group_id, token, kind):
        raise HTTPException(status_code=403, detail=f"Invalid {kind} token")


@app.get("/health", response_model=StatusResponse)
def health() -> StatusResponse:
    return StatusResponse(status="ok")


@app.post("/api/groups", response_model=CreateGroupResponse)
def create_group(request: CreateGroupRequest) -> CreateGroupResponse:
    try:
        access = web_access.create_web_group(request.title.strip())
    except DuplicateGroupName as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return CreateGroupResponse(
        group_id=access.group_id,
        title=access.title,
        invite_token=access.invite_token,
        admin_token=access.admin_token,
    )


@app.get("/api/groups/{group_id}", response_model=GroupResponse)
def get_group(group_id: int, invite_token: str = Query(...)) -> GroupResponse:
    require_token(group_id, invite_token, "invite")
    session = service.get_session(group_id, group_or_404(group_id).title)
    return GroupResponse(
        group_id=group_id,
        title=session.group.title,
        status=session.status.value,
        participants=[{"id": str(user.id), "name": user.display_name} for user in session.participants],
    )


@app.post("/api/groups/{group_id}/join", response_model=ParticipantAccessResponse)
def join_group(group_id: int, request: JoinRequest) -> ParticipantAccessResponse:
    require_token(group_id, request.invite_token, "invite")
    session = service.get_session(group_id, group_or_404(group_id).title)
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
    participant_token = web_access.create_participant_token(group_id, user.id)
    return ParticipantAccessResponse(participant_id=str(user.id), participant_token=participant_token, name=user.display_name)


@app.delete("/api/groups/{group_id}/participants/{participant_id}", response_model=StatusResponse, response_model_exclude_none=True)
def remove_participant(group_id: int, participant_id: int, request: AdminRequest) -> StatusResponse:
    require_token(group_id, request.admin_token, "admin")
    group = group_or_404(group_id)
    session = service.get_session(group_id, group.title)
    if session.started:
        raise HTTPException(status_code=409, detail="Participants cannot be removed after the draw has started")
    if not any(user.id == participant_id for user in session.participants):
        raise HTTPException(status_code=404, detail="Participant not found")
    try:
        service.remove_participant(group_id, participant_id, group.title)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return StatusResponse(status="removed")


@app.post("/api/groups/{group_id}/start", response_model=StartGroupResponse)
def start_group(group_id: int, request: AdminRequest) -> StartGroupResponse:
    require_token(group_id, request.admin_token, "admin")
    try:
        session = service.start(group_id, group_or_404(group_id).title)
    except (CircleAlreadySeen, ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return StartGroupResponse(status=session.status.value, participant_count=len(session.participants))


@app.get("/api/groups/{group_id}/assignment", response_model=AssignmentResponse)
def get_assignment(group_id: int, participant_id: int, participant_token: str = Query(...)) -> AssignmentResponse:
    group = group_or_404(group_id)
    if not web_access.verify_participant_token(group_id, participant_id, participant_token):
        raise HTTPException(status_code=403, detail="Invalid participant token")
    session = service.get_session(group_id, group.title)
    if not session.started:
        raise HTTPException(status_code=409, detail="The draw has not started yet")
    recipient_id = session.circle.assignment_map.get(participant_id)
    recipient = next((user for user in session.participants if user.id == recipient_id), None)
    if recipient is None:
        raise HTTPException(status_code=404, detail="Assignment not found")
    return AssignmentResponse(group_title=session.group.title, recipient=recipient.display_name)


@app.get("/api/groups/{group_id}/admin", response_model=AdminGroupResponse)
def admin_group(group_id: int, admin_token: str = Query(...)) -> AdminGroupResponse:
    require_token(group_id, admin_token, "admin")
    session = service.get_session(group_id, group_or_404(group_id).title)
    blocked_history = session.history[:-1] if session.circle else session.history
    return AdminGroupResponse(
        group_id=group_id,
        title=session.group.title,
        status=session.status.value,
        participants=[{"id": str(user.id), "name": user.display_name} for user in session.participants],
        blocked_pairs=[[str(user_id) for user_id in pair.to_dict()] for pair in session.blocked_pairs],
        blocked_circles=[
            BlockedCircleResponse(
                circle_hash=history.circle_hash,
                created_at=history.created_at,
                label=history.display_label,
                draw_date=history.draw_date,
                participants=[
                    {"id": str(user.id), "name": user.display_name}
                    for user in history.users
                ],
            )
            for history in blocked_history
        ],
    )


@app.post("/api/groups/{group_id}/invite-token", response_model=InviteTokenResponse)
def rotate_invite_token(group_id: int, request: AdminRequest) -> InviteTokenResponse:
    require_token(group_id, request.admin_token, "admin")
    try:
        token = web_access.rotate_invite_token(group_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return InviteTokenResponse(invite_token=token)


@app.post("/api/groups/{group_id}/block-pair", response_model=StatusResponse, response_model_exclude_none=True)
def block_pair(group_id: int, request: PairRequest) -> StatusResponse:
    require_token(group_id, request.admin_token, "admin")
    session = service.get_session(group_id, group_or_404(group_id).title)
    try:
        user_a_id = int(request.user_a_id)
        user_b_id = int(request.user_b_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Participant IDs must be numeric strings") from exc
    user_a = next((user for user in session.participants if user.id == user_a_id), None)
    user_b = next((user for user in session.participants if user.id == user_b_id), None)
    if user_a is None or user_b is None:
        raise HTTPException(status_code=404, detail="Both participants must exist")
    already_blocked = any(
        pair.key == frozenset((user_a_id, user_b_id))
        for pair in session.blocked_pairs
    )
    try:
        service.block_pair(group_id, user_a, user_b, session.group.title)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if already_blocked:
        return StatusResponse(
            status="already_blocked",
            message="That pair was already blocked.",
        )
    return StatusResponse(
        status="blocked",
        message="The pair was blocked successfully.",
    )


@app.delete("/api/groups/{group_id}/block-pair/{user_a_id}/{user_b_id}", response_model=StatusResponse, response_model_exclude_none=True)
def unblock_pair(group_id: int, user_a_id: str, user_b_id: str, request: AdminRequest) -> StatusResponse:
    require_token(group_id, request.admin_token, "admin")
    group = group_or_404(group_id)
    try:
        user_a = int(user_a_id)
        user_b = int(user_b_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Participant IDs must be numeric strings") from exc
    try:
        service.unblock_pair(group_id, user_a, user_b, group.title)
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return StatusResponse(status="unblocked")


@app.post("/api/groups/{group_id}/block-circle", response_model=StatusResponse, response_model_exclude_none=True)
def block_circle(group_id: int, request: BlockCircleRequest) -> StatusResponse:
    require_token(group_id, request.admin_token, "admin")
    session = service.get_session(group_id, group_or_404(group_id).title)
    try:
        user_ids = [int(user_id) for user_id in request.user_ids]
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Participant IDs must be numeric strings") from exc
    users_by_id = {user.id: user for user in session.participants}
    if len(set(user_ids)) != len(user_ids) or set(user_ids) != set(users_by_id):
        raise HTTPException(status_code=400, detail="The blocked circle must contain every participant exactly once, in gifting order.")
    circle_hash = Circle(tuple(users_by_id[user_id] for user_id in user_ids)).hash
    already_blocked = any(
        history.circle_hash == circle_hash for history in session.history
    )
    try:
        service.block_circle(
            group_id,
            [users_by_id[user_id] for user_id in user_ids],
            session.group.title,
            request.label,
            request.draw_date,
        )
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if already_blocked:
        return StatusResponse(
            status="already_blocked",
            message="That circle was already blocked.",
        )
    return StatusResponse(
        status="blocked",
        message="The circle was added to the blocked history.",
    )


@app.delete("/api/groups/{group_id}/block-circle/{circle_hash}", response_model=StatusResponse, response_model_exclude_none=True)
def unblock_circle(group_id: int, circle_hash: str, request: AdminRequest) -> StatusResponse:
    require_token(group_id, request.admin_token, "admin")
    group = group_or_404(group_id)
    try:
        service.unblock_circle(group_id, circle_hash, group.title)
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return StatusResponse(
        status="unblocked",
        message="The blocked circle has been removed.",
    )
