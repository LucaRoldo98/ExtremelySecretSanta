export type Participant = { id: number; name: string };
export type Group = {
  group_id: number;
  title: string;
  status: string;
  participants: Participant[];
  blocked_pairs?: unknown[];
};
export type CreatedGroup = {
  group_id: number;
  title: string;
  invite_token: string;
  admin_token: string;
};
export type ParticipantAccess = {
  participant_id: number;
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
    participantId: number,
    participantToken: string,
  ) =>
    request<Assignment>(
      `/api/groups/${id}/assignment?participant_id=${participantId}&participant_token=${encodeURIComponent(participantToken)}`,
    ),
  getAdminGroup: (id: string | undefined, token: string) =>
    request<Group>(
      `/api/groups/${id}/admin?admin_token=${encodeURIComponent(token)}`,
    ),
  startGroup: (id: string | undefined, token: string) =>
    request<{ status: string }>(`/api/groups/${id}/start`, {
      method: "POST",
      body: JSON.stringify({ admin_token: token }),
    }),
  blockPair: (
    id: string | undefined,
    token: string,
    userAId: number,
    userBId: number,
  ) =>
    request<{ status: string }>(`/api/groups/${id}/block-pair`, {
      method: "POST",
      body: JSON.stringify({
        admin_token: token,
        user_a_id: userAId,
        user_b_id: userBId,
      }),
    }),
  blockCircle: (id: string | undefined, token: string, userIds: number[]) =>
    request<{ status: string }>(`/api/groups/${id}/block-circle`, {
      method: "POST",
      body: JSON.stringify({ admin_token: token, user_ids: userIds }),
    }),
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
