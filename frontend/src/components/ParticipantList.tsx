import type { Participant } from "../api";

export default function ParticipantList({
  participants = [],
}: {
  participants?: Participant[];
}) {
  return (
    <ul className="participant-list">
      {participants.map((participant) => (
        <li key={participant.id}>{participant.name}</li>
      ))}
    </ul>
  );
}
