"""HTTP request and response models for the FastAPI adapter.

These schemas describe the public API. They intentionally do not replace the
domain entities in ``domain.py``.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class CreateGroupRequest(BaseModel):
    title: str = Field(min_length=1, max_length=100)


class JoinRequest(BaseModel):
    invite_token: str
    name: str = Field(min_length=1, max_length=100)


class AdminRequest(BaseModel):
    admin_token: str


class PairRequest(AdminRequest):
    user_a_id: str
    user_b_id: str


class BlockCircleRequest(AdminRequest):
    user_ids: list[str] = Field(min_length=2)


class ParticipantResponse(BaseModel):
    id: str
    name: str


class CreateGroupResponse(BaseModel):
    group_id: int
    title: str
    invite_token: str
    admin_token: str


class InviteTokenResponse(BaseModel):
    invite_token: str


class GroupResponse(BaseModel):
    group_id: int
    title: str
    status: str
    participants: list[ParticipantResponse]


class ParticipantAccessResponse(BaseModel):
    participant_id: str
    participant_token: str
    name: str


class StartGroupResponse(BaseModel):
    status: str
    participant_count: int


class AssignmentResponse(BaseModel):
    group_title: str
    recipient: str


class AdminGroupResponse(GroupResponse):
    blocked_pairs: list[list[str]]


class StatusResponse(BaseModel):
    status: str
