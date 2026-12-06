import type { Participant } from "../api";

export default function UserIdTable({
  participants,
}: {
  participants: Participant[];
}) {
  return (
    <div className="user-id-table-wrapper">
      <table className="user-id-table">
        <caption>Use these values when entering user IDs for blocked circles or pairs.</caption>
        <thead>
          <tr>
            <th scope="col">Username / name</th>
            <th scope="col">User ID</th>
          </tr>
        </thead>
        <tbody>
          {participants.map((participant) => (
            <tr key={participant.id}>
              <td>{participant.name}</td>
              <td>
                <code>{participant.id}</code>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
