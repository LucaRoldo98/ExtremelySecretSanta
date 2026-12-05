export default function AssignmentCard({ assignment }) {
  return (
    <section className="assignment-card">
      <span className="eyebrow">Your assignment</span>
      <h2>{assignment.recipient}</h2>
      <p>For the group “{assignment.group_title}”. Keep it secret.</p>
    </section>
  );
}
