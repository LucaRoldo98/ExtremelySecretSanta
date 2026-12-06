import { useEffect, useState } from "react";
import { useParams, useSearchParams } from "react-router-dom";
import { api } from "../api";
import type { Group } from "../api";
import ErrorMessage from "../components/ErrorMessage";
import UserIdTable from "../components/UserIdTable";
import CopyButton from "../components/CopyButton";
import { getStatusLabel } from "../status";

export default function AdminPage() {
  const { groupId } = useParams();
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") || "";
  const [group, setGroup] = useState<Group | null>(null);
  const [selected, setSelected] = useState<string[]>([]);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");
  const [inviteUrl, setInviteUrl] = useState("");
  async function refresh() {
    try {
      setGroup(await api.getAdminGroup(groupId, token));
    } catch (caught) {
      setError(caught.message);
    }
  }
  useEffect(() => {
    refresh();
  }, [groupId, token]);
  async function start() {
    try {
      await api.startGroup(groupId, token);
      await refresh();
    } catch (caught) {
      setError(caught.message);
    }
  }
  async function generateInviteLink() {
    try {
      const { invite_token } = await api.rotateInviteToken(groupId, token);
      setInviteUrl(
        `${window.location.origin}/groups/${groupId}?token=${invite_token}`,
      );
    } catch (caught) {
      setError(caught.message);
    }
  }
  async function blockPair() {
    if (selected.length !== 2) return;
    try {
      await api.blockPair(groupId, token, selected[0], selected[1]);
      const selectedNames = selected.map(
        (id) => group?.participants.find((participant) => participant.id === id)?.name || id,
      );
      setSelected([]);
      setFeedback(`${selectedNames[0]} and ${selectedNames[1]} are now blocked from gifting to each other.`);
      await refresh();
    } catch (caught) {
      setError(caught.message);
    }
  }
  async function blockCircle() {
    try {
      await api.blockCircle(
        groupId,
        token,
        group.participants.map((participant) => participant.id),
      );
      setFeedback("The displayed circle order has been blocked.");
      await refresh();
    } catch (caught) {
      setError(caught.message);
    }
  }
  async function unblockPair(firstId: string, secondId: string) {
    try {
      await api.unblockPair(groupId, token, firstId, secondId);
      setFeedback("The blocked pair has been removed.");
      await refresh();
    } catch (caught) {
      setError(caught.message);
    }
  }
  async function removeParticipant(participantId: string, name: string) {
    if (!window.confirm(`Remove ${name} so they can join again?`)) return;
    try {
      await api.removeParticipant(groupId, token, participantId);
      setSelected((current) => current.filter((id) => id !== participantId));
      await refresh();
    } catch (caught) {
      setError(caught.message);
    }
  }
  function toggle(id) {
    setSelected((current) =>
      current.includes(id)
        ? current.filter((value) => value !== id)
        : [...current, id].slice(-2),
    );
  }
  if (!group)
    return (
      <div className="page narrow">
        <ErrorMessage message={error || "Loading admin page…"} />
      </div>
    );
  return (
    <div className="page narrow">
      <section className="page-heading">
        <span className="eyebrow">Admin</span>
        <h1>{group.title}</h1>
        <p>
          Status: <span className={`status-badge status-${group.status}`}>{getStatusLabel(group.status)}</span>
        </p>
      </section>
      <section className="panel">
        <h2>Participants</h2>
        <UserIdTable
          participants={group.participants}
          onRemove={
            group.status === "open"
              ? (participant) => removeParticipant(participant.id, participant.name)
              : undefined
          }
        />
        <div className="admin-actions">
          <button onClick={start} disabled={group.status === "active"}>
            🎄 Start draw
          </button>
          <button
            className="secondary"
            onClick={blockPair}
            disabled={selected.length !== 2 || group.status === "active"}
          >
            🎁 Block selected pair
          </button>
          <button
            className="secondary"
            onClick={blockCircle}
            disabled={
              group.participants.length < 2 || group.status === "active"
            }
          >
            ✨ Block displayed circle order
          </button>
        </div>
        <p className="help-text">
          The circle is recorded in the participant order shown above.
        </p>
        {group.blocked_pairs && group.blocked_pairs.length > 0 && (
          <div className="blocked-pairs">
            <h3>Blocked pairs</h3>
            <ul>
              {group.blocked_pairs.map(([firstId, secondId]) => {
                const first = group.participants.find((participant) => participant.id === firstId);
                const second = group.participants.find((participant) => participant.id === secondId);
                return (
                  <li key={`${firstId}-${secondId}`}>
                    <span className="blocked-pair-names">
                      {first?.name || firstId} <span aria-hidden="true">↔</span>{" "}
                      {second?.name || secondId}
                    </span>
                    {group.status === "open" && (
                      <button
                        className="table-action-button"
                        type="button"
                        onClick={() => unblockPair(firstId, secondId)}
                      >
                        Unblock
                      </button>
                    )}
                  </li>
                );
              })}
            </ul>
          </div>
        )}
        <div className="select-list">
          {group.participants.map((participant) => (
            <label key={participant.id}>
              <input
                type="checkbox"
                checked={selected.includes(participant.id)}
                onChange={() => toggle(participant.id)}
                disabled={group.status === "active"}
              />
              {participant.name}
            </label>
          ))}
        </div>
      </section>
      <section className="panel invite-panel">
        <h2>Participant invite</h2>
        <p className="help-text">
          Generate a fresh invite link to share. Generating a new link invalidates the previous one.
        </p>
        <button className="secondary" onClick={generateInviteLink}>
          🔗 Generate invite link
        </button>
        {inviteUrl && (
          <div className="share-link">
            <code>{inviteUrl}</code>
            <CopyButton value={inviteUrl} />
          </div>
        )}
      </section>
      {feedback && <p className="action-feedback">✓ {feedback}</p>}
      <ErrorMessage message={error} />
    </div>
  );
}
