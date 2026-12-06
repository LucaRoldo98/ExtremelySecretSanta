import { useParams } from "react-router-dom";
import { loadParticipantAccess } from "../api";
import AssignmentCard from "../components/AssignmentCard";
import ErrorMessage from "../components/ErrorMessage";
import { useAssignment } from "../hooks";

export default function AssignmentPage() {
  const { groupId } = useParams();
  const access = loadParticipantAccess(groupId);
  const assignmentQuery = useAssignment(groupId, access, true);
  const error = !access
    ? "This browser has no participant access for this group."
    : assignmentQuery.error?.message || "";
  return (
    <div className="page narrow">
      {assignmentQuery.data ? (
        <AssignmentCard assignment={assignmentQuery.data} />
      ) : (
        <ErrorMessage message={error || "Loading assignment…"} />
      )}
    </div>
  );
}
