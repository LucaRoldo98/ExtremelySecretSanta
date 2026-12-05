import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api, loadParticipantAccess } from "../api";
import type { Assignment } from "../api";
import AssignmentCard from "../components/AssignmentCard";
import ErrorMessage from "../components/ErrorMessage";

export default function AssignmentPage() {
  const { groupId } = useParams();
  const [assignment, setAssignment] = useState<Assignment | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    const access = loadParticipantAccess(groupId);
    if (!access) {
      setError("This browser has no participant access for this group.");
      return;
    }
    api
      .getAssignment(groupId, access.participant_id, access.participant_token)
      .then(setAssignment)
      .catch((caught) => setError(caught.message));
  }, [groupId]);
  return (
    <div className="page narrow">
      {assignment ? (
        <AssignmentCard assignment={assignment} />
      ) : (
        <ErrorMessage message={error || "Loading assignment…"} />
      )}
    </div>
  );
}
