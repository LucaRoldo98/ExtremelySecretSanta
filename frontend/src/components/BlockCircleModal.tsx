import { useEffect, useState } from "react";
import Modal from "./Modal";
import type { BlockedCircle, Participant } from "../api";

type BlockCircleModalProps = {
  isOpen: boolean;
  participants: Participant[];
  blockedCircles: BlockedCircle[];
  onClose: () => void;
  onSubmit: (orderedIds: string[], label: string, drawDate: string) => void;
  onUnblock: (circleHash: string) => void;
};

function circlePreview(participants: Participant[]) {
  if (participants.length === 0) return "No participants selected yet.";
  return `${participants.map((participant) => participant.name).join(" → ")} → ${participants[0].name}`;
}

export default function BlockCircleModal({
  isOpen,
  participants,
  blockedCircles,
  onClose,
  onSubmit,
  onUnblock,
}: BlockCircleModalProps) {
  const [orderedParticipants, setOrderedParticipants] = useState(participants);
  const [activeView, setActiveView] = useState<"create" | "history">("create");
  const [draggedId, setDraggedId] = useState<string | null>(null);
  const [label, setLabel] = useState("");
  const [drawDate, setDrawDate] = useState("");

  useEffect(() => {
    if (isOpen) setOrderedParticipants(participants);
  }, [isOpen, participants]);

  function moveParticipant(index: number, direction: -1 | 1) {
    const targetIndex = index + direction;
    if (targetIndex < 0 || targetIndex >= orderedParticipants.length) return;
    setOrderedParticipants((current) => {
      const next = [...current];
      [next[index], next[targetIndex]] = [next[targetIndex], next[index]];
      return next;
    });
  }

  function dropParticipant(targetId: string) {
    if (!draggedId || draggedId === targetId) return;
    setOrderedParticipants((current) => {
      const next = [...current];
      const fromIndex = next.findIndex((participant) => participant.id === draggedId);
      const toIndex = next.findIndex((participant) => participant.id === targetId);
      const [moved] = next.splice(fromIndex, 1);
      next.splice(toIndex, 0, moved);
      return next;
    });
    setDraggedId(null);
  }

  return (
    <Modal isOpen={isOpen} title="Block a circle" onClose={onClose}>
      <div className="modal-tabs" role="tablist" aria-label="Circle settings">
        <button
          className={activeView === "create" ? "is-active" : ""}
          type="button"
          role="tab"
          aria-selected={activeView === "create"}
          onClick={() => setActiveView("create")}
        >
          Create blocked circle
        </button>
        <button
          className={activeView === "history" ? "is-active" : ""}
          type="button"
          role="tab"
          aria-selected={activeView === "history"}
          onClick={() => setActiveView("history")}
        >
          Previous circles ({blockedCircles.length})
        </button>
      </div>

      {activeView === "create" ? (
        <>
          <p className="modal-intro">
            Want to avoid repeating a past-year configuration? Voilà. Arrange
            everyone in gifting order, then block the circle.
          </p>
          <div className="circle-preview">
            <span>Preview</span>
            <strong>{circlePreview(orderedParticipants)}</strong>
          </div>
          <div className="circle-metadata">
            <label htmlFor="circle-label">Label (optional)</label>
            <input
              id="circle-label"
              value={label}
              onChange={(event) => setLabel(event.target.value)}
              placeholder="Secret Santa 24, 12, 25"
              maxLength={150}
            />
            <label htmlFor="circle-draw-date">Original draw date (optional)</label>
            <input
              id="circle-draw-date"
              type="date"
              value={drawDate}
              onChange={(event) => setDrawDate(event.target.value)}
            />
            <p className="help-text">
              Without a custom label, we generate “Secret Santa DD, MM, YY” from this date.
            </p>
          </div>
          <ol className="reorder-list">
            {orderedParticipants.map((participant, index) => (
              <li
                key={participant.id}
                draggable
                onDragStart={() => setDraggedId(participant.id)}
                onDragOver={(event) => event.preventDefault()}
                onDrop={() => dropParticipant(participant.id)}
              >
                <span className="drag-handle" aria-hidden="true">⋮⋮</span>
                <span className="reorder-number">{index + 1}</span>
                <span>{participant.name}</span>
                <span className="reorder-actions">
                  <button
                    type="button"
                    aria-label={`Move ${participant.name} up`}
                    onClick={() => moveParticipant(index, -1)}
                    disabled={index === 0}
                  >
                    ↑
                  </button>
                  <button
                    type="button"
                    aria-label={`Move ${participant.name} down`}
                    onClick={() => moveParticipant(index, 1)}
                    disabled={index === orderedParticipants.length - 1}
                  >
                    ↓
                  </button>
                </span>
              </li>
            ))}
          </ol>
          <p className="help-text">
            The last person gives to the first person. Drag names or use the
            arrows to change the order.
          </p>
          <div className="modal-actions">
            <button
              type="button"
              onClick={() =>
                onSubmit(
                  orderedParticipants.map((participant) => participant.id),
                  label,
                  drawDate,
                )
              }
              disabled={orderedParticipants.length < 2}
            >
              Block this circle
            </button>
          </div>
        </>
      ) : (
        <div className="circle-history-list">
          <p className="modal-intro">
            These circles are remembered so future draws do not repeat them.
          </p>
          {blockedCircles.length === 0 ? (
            <p className="help-text">No blocked circles yet.</p>
          ) : (
            blockedCircles.map((circle, index) => (
              <article className="circle-history-card" key={circle.circle_hash}>
                <div className="circle-history-heading">
                  <strong>{circle.label || `Circle ${index + 1}`}</strong>
                  <button
                    className="table-action-button"
                    type="button"
                    onClick={() => onUnblock(circle.circle_hash)}
                  >
                    Unblock
                  </button>
                </div>
                <p>{circlePreview(circle.participants)}</p>
                <small>
                  Draw date: {circle.draw_date || "Unknown"} · Added: {new Date(circle.created_at).toLocaleString()}
                </small>
              </article>
            ))
          )}
        </div>
      )}
    </Modal>
  );
}
