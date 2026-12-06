import type { Participant } from "../api";

export default function UserIdTable({
  participants,
  onRemove,
}: {
  participants: Participant[];
  onRemove?: (participant: Participant) => void;
}) {
  return (
    <div className="user-id-table-wrapper">
      <table className="user-id-table">
        <caption>Use these values when entering user IDs for blocked circles or pairs.</caption>
        <thead>
          <tr>
            <th scope="col">Username / name</th>
            <th scope="col">User ID</th>
            {onRemove && <th scope="col">Recovery</th>}
          </tr>
        </thead>
        <tbody>
          {participants.map((participant) => (
            <tr key={participant.id}>
              <td>{participant.name}</td>
              <td>
                <code>{participant.id}</code>
              </td>
              {onRemove && (
                <td>
                  <button
                    className="table-action-button"
                    type="button"
                    onClick={() => onRemove(participant)}
                  >
                    Remove
                  </button>
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
