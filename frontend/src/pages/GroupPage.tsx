import { useEffect, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { api, loadParticipantAccess, saveParticipantAccess } from "../api";
import type { Assignment, Group, ParticipantAccess } from "../api";
import AssignmentCard from "../components/AssignmentCard";
import ErrorMessage from "../components/ErrorMessage";
import JoinForm from "../components/JoinForm";
import ParticipantList from "../components/ParticipantList";
import { getStatusLabel } from "../status";

export default function GroupPage() {
  const { groupId } = useParams();
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") || "";
  const [group, setGroup] = useState<Group | null>(null);
  const [access, setAccess] = useState<ParticipantAccess | null>(() =>
    loadParticipantAccess(groupId),
  );
  const [assignment, setAssignment] = useState<Assignment | null>(null);
  const [error, setError] = useState("");

  async function refresh() {
    try {
      setGroup(await api.getGroup(groupId, token));
    } catch (caught) {
      setError(caught.message);
    }
  }
  useEffect(() => {
    refresh();
  }, [groupId, token]);

  async function join(name) {
    const joined = await api.joinGroup(groupId, token, name);
    saveParticipantAccess(groupId, joined);
    setAccess(joined);
    await refresh();
  }

  async function getAssignment() {
    try {
      setAssignment(
        await api.getAssignment(
          groupId,
          access.participant_id,
          access.participant_token,
        ),
      );
    } catch (caught) {
      setError(caught.message);
    }
  }

  if (!group)
    return (
      <div className="page narrow">
        <ErrorMessage message={error || "Loading group…"} />
      </div>
    );
  return (
    <div className="page narrow">
      <section className="page-heading">
        <span className="eyebrow">Secret Santa group</span>
        <h1>{group.title}</h1>
        <p>
          <span className={`status-badge status-${group.status}`}>{getStatusLabel(group.status)}</span>{" "}
          {group.status === "active"
            ? "The draw is active."
            : "Join before the administrator starts the draw."}
        </p>
      </section>
      <section className="panel">
        <h2>Participants</h2>
        <ParticipantList participants={group.participants} />
      </section>
      {!access && group.status === "open" && (
        <section className="panel">
          <h2>Join the group</h2>
          <JoinForm onJoin={join} />
        </section>
      )}
      {access && (
        <section className="panel">
          <h2>Welcome, {access.name}</h2>
          <button onClick={getAssignment} disabled={group.status !== "active"}>
            🎁 Show my assignment
          </button>
          {assignment && <AssignmentCard assignment={assignment} />}
        </section>
      )}
      <ErrorMessage message={error} />
      <Link to="/">Create another group</Link>
    </div>
  );
}
