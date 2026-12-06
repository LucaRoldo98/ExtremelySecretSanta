export type Participant = { id: string; name: string };
export type BlockedCircle = {
  circle_hash: string;
  created_at: string;
  label: string;
  draw_date: string | null;
  participants: Participant[];
};
export type Group = {
  group_id: number;
  title: string;
  status: string;
  participants: Participant[];
  blocked_pairs?: string[][];
  blocked_circles?: BlockedCircle[];
};
export type CreatedGroup = {
  group_id: number;
  title: string;
  invite_token: string;
  admin_token: string;
};
export type ParticipantAccess = {
  participant_id: string;
  participant_token: string;
  name: string;
};
export type Assignment = { group_title: string; recipient: string };

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(payload.detail || "The request failed.");
  return payload as T;
}

export const api = {
  createGroup: (title: string) =>
    request<CreatedGroup>("/api/groups", {
      method: "POST",
      body: JSON.stringify({ title }),
    }),
  getGroup: (id: string | undefined, token: string) =>
    request<Group>(
      `/api/groups/${id}?invite_token=${encodeURIComponent(token)}`,
    ),
  joinGroup: (id: string | undefined, inviteToken: string, name: string) =>
    request<ParticipantAccess>(`/api/groups/${id}/join`, {
      method: "POST",
      body: JSON.stringify({ invite_token: inviteToken, name }),
    }),
  getAssignment: (
    id: string | undefined,
    participantId: string,
    participantToken: string,
  ) =>
    request<Assignment>(
      `/api/groups/${id}/assignment?participant_id=${participantId}&participant_token=${encodeURIComponent(participantToken)}`,
    ),
  getAdminGroup: (id: string | undefined, token: string) =>
    request<Group>(
      `/api/groups/${id}/admin?admin_token=${encodeURIComponent(token)}`,
    ),
  rotateInviteToken: (id: string | undefined, token: string) =>
    request<{ invite_token: string }>(`/api/groups/${id}/invite-token`, {
      method: "POST",
      body: JSON.stringify({ admin_token: token }),
    }),
  startGroup: (id: string | undefined, token: string) =>
    request<{ status: string }>(`/api/groups/${id}/start`, {
      method: "POST",
      body: JSON.stringify({ admin_token: token }),
    }),
  blockPair: (
    id: string | undefined,
    token: string,
    userAId: string,
    userBId: string,
  ) =>
    request<{ status: string; message?: string }>(
      `/api/groups/${id}/block-pair`,
      {
        method: "POST",
        body: JSON.stringify({
          admin_token: token,
          user_a_id: userAId,
          user_b_id: userBId,
        }),
      },
    ),
  unblockPair: (
    id: string | undefined,
    token: string,
    userAId: string,
    userBId: string,
  ) =>
    request<{ status: string }>(
      `/api/groups/${id}/block-pair/${userAId}/${userBId}`,
      {
        method: "DELETE",
        body: JSON.stringify({ admin_token: token }),
      },
    ),
  unblockCircle: (id: string | undefined, token: string, circleHash: string) =>
    request<{ status: string; message?: string }>(
      `/api/groups/${id}/block-circle/${circleHash}`,
      {
        method: "DELETE",
        body: JSON.stringify({ admin_token: token }),
      },
    ),
  blockCircle: (
    id: string | undefined,
    token: string,
    userIds: string[],
    label?: string,
    drawDate?: string,
  ) =>
    request<{ status: string; message?: string }>(
      `/api/groups/${id}/block-circle`,
      {
        method: "POST",
        body: JSON.stringify({
          admin_token: token,
          user_ids: userIds,
          label,
          draw_date: drawDate,
        }),
      },
    ),
  removeParticipant: (
    id: string | undefined,
    token: string,
    participantId: string,
  ) =>
    request<{ status: string }>(
      `/api/groups/${id}/participants/${participantId}`,
      {
        method: "DELETE",
        body: JSON.stringify({ admin_token: token }),
      },
    ),
};

export function saveParticipantAccess(
  groupId: string | undefined,
  access: ParticipantAccess,
) {
  localStorage.setItem(`secret-santa:${groupId}`, JSON.stringify(access));
}

export function loadParticipantAccess(
  groupId: string | undefined,
): ParticipantAccess | null {
  const saved = localStorage.getItem(`secret-santa:${groupId}`);
  return saved ? (JSON.parse(saved) as ParticipantAccess) : null;
}
