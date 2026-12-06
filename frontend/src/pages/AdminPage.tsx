import { useEffect, useState } from "react";
import { useParams, useSearchParams } from "react-router-dom";
import { api } from "../api";
import type { Group } from "../api";
import ErrorMessage from "../components/ErrorMessage";
import ParticipantList from "../components/ParticipantList";
import UserIdTable from "../components/UserIdTable";

export default function AdminPage() {
  const { groupId } = useParams();
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") || "";
  const [group, setGroup] = useState<Group | null>(null);
  const [selected, setSelected] = useState<number[]>([]);
  const [error, setError] = useState("");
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
  async function blockPair() {
    if (selected.length !== 2) return;
    try {
      await api.blockPair(groupId, token, selected[0], selected[1]);
      setSelected([]);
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
          Status: <span className={`status-badge status-${group.status}`}>{group.status}</span>
        </p>
      </section>
      <section className="panel">
        <h2>Participants</h2>
        <UserIdTable participants={group.participants} />
        <ParticipantList
          participants={group.participants.map((participant) => ({
            ...participant,
            name: `${participant.name} · ${participant.id}`,
          }))}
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
      <ErrorMessage message={error} />
    </div>
  );
}
