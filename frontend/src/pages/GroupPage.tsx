import { useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { loadParticipantAccess, saveParticipantAccess } from "../api";
import type { ParticipantAccess } from "../api";
import AssignmentCard from "../components/AssignmentCard";
import ErrorMessage from "../components/ErrorMessage";
import JoinForm from "../components/JoinForm";
import ParticipantList from "../components/ParticipantList";
import { getStatusLabel } from "../status";
import { useAssignment, useGroup, useJoinGroup } from "../hooks";

export default function GroupPage() {
  const { groupId } = useParams();
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") || "";
  const [access, setAccess] = useState<ParticipantAccess | null>(() =>
    loadParticipantAccess(groupId),
  );
  const groupQuery = useGroup(groupId, token);
  const joinGroup = useJoinGroup(groupId, token);
  const assignmentQuery = useAssignment(groupId, access);
  const group = groupQuery.data;

  async function join(name) {
    const joined = await joinGroup.mutateAsync(name);
    saveParticipantAccess(groupId, joined);
    setAccess(joined);
  }

  async function getAssignment() {
    await assignmentQuery.refetch();
  }

  if (!group)
    return (
      <div className="page narrow">
        <ErrorMessage
          message={groupQuery.error?.message || joinGroup.error?.message || "Loading group…"}
        />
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
          <JoinForm onJoin={join} loading={joinGroup.isPending} />
        </section>
      )}
      {access && (
        <section className="panel">
          <h2>Welcome, {access.name}</h2>
          <button onClick={getAssignment} disabled={group.status !== "active"}>
            🎁 Show my assignment
          </button>
          {assignmentQuery.data && <AssignmentCard assignment={assignmentQuery.data} />}
        </section>
      )}
      <ErrorMessage message={assignmentQuery.error?.message || ""} />
      <Link to="/">Create another group</Link>
    </div>
  );
}
