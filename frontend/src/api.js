const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function request(path, options = {}) {
  const response = await fetch(`${API_URL}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(payload.detail || "The request failed.");
  return payload;
}

export const api = {
  createGroup: (title) => request("/api/groups", { method: "POST", body: JSON.stringify({ title }) }),
  getGroup: (id, token) => request(`/api/groups/${id}?invite_token=${encodeURIComponent(token)}`),
  joinGroup: (id, inviteToken, name) => request(`/api/groups/${id}/join`, { method: "POST", body: JSON.stringify({ invite_token: inviteToken, name }) }),
  getAssignment: (id, participantId, participantToken) => request(`/api/groups/${id}/assignment?participant_id=${participantId}&participant_token=${encodeURIComponent(participantToken)}`),
  getAdminGroup: (id, token) => request(`/api/groups/${id}/admin?admin_token=${encodeURIComponent(token)}`),
  startGroup: (id, token) => request(`/api/groups/${id}/start`, { method: "POST", body: JSON.stringify({ admin_token: token }) }),
  blockPair: (id, token, userAId, userBId) => request(`/api/groups/${id}/block-pair`, { method: "POST", body: JSON.stringify({ admin_token: token, user_a_id: userAId, user_b_id: userBId }) }),
};

export function saveParticipantAccess(groupId, access) {
  localStorage.setItem(`secret-santa:${groupId}`, JSON.stringify(access));
}

export function loadParticipantAccess(groupId) {
  const saved = localStorage.getItem(`secret-santa:${groupId}`);
  return saved ? JSON.parse(saved) : null;
}
