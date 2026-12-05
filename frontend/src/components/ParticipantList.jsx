export default function ParticipantList({ participants = [] }) {
  return (
    <ul className="participant-list">
      {participants.map((participant) => <li key={participant.id}>{participant.name}</li>)}
    </ul>
  );
}
