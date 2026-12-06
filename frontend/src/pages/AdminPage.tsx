import { useState } from "react";
import { useParams, useSearchParams } from "react-router-dom";
import type { Group } from "../api";
import ErrorMessage from "../components/ErrorMessage";
import UserIdTable from "../components/UserIdTable";
import CopyButton from "../components/CopyButton";
import Modal from "../components/Modal";
import NotificationToast from "../components/NotificationToast";
import BlockCircleModal from "../components/BlockCircleModal";
import { getStatusLabel } from "../status";
import {
  useAdminGroup,
  useBlockCircle,
  useBlockPair,
  useRemoveParticipant,
  useRotateInviteToken,
  useStartGroup,
  useUnblockPair,
  useUnblockCircle,
} from "../hooks";

export default function AdminPage() {
  const { groupId } = useParams();
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") || "";
  const [selected, setSelected] = useState<string[]>([]);
  const [isPairModalOpen, setIsPairModalOpen] = useState(false);
  const [isCircleModalOpen, setIsCircleModalOpen] = useState(false);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");
  const [inviteUrl, setInviteUrl] = useState("");
  const groupQuery = useAdminGroup(groupId, token);
  const startGroup = useStartGroup(groupId, token);
  const rotateInviteToken = useRotateInviteToken(groupId, token);
  const blockPairMutation = useBlockPair(groupId, token);
  const unblockPairMutation = useUnblockPair(groupId, token);
  const unblockCircleMutation = useUnblockCircle(groupId, token);
  const blockCircleMutation = useBlockCircle(groupId, token);
  const removeParticipantMutation = useRemoveParticipant(groupId, token);
  const group: Group | null = groupQuery.data || null;
  async function start() {
    try {
      await startGroup.mutateAsync();
      setFeedback("The draw has started and assignments are ready.");
    } catch (caught) {
      setError(caught.message);
    }
  }
  async function generateInviteLink() {
    try {
      const { invite_token } = await rotateInviteToken.mutateAsync();
      setInviteUrl(
        `${window.location.origin}/groups/${groupId}?token=${invite_token}`,
      );
    } catch (caught) {
      setError(caught.message);
    }
  }
  async function blockPair() {
    if (selected.length !== 2) return;
    try {
      const response = await blockPairMutation.mutateAsync({
        firstId: selected[0],
        secondId: selected[1],
      });
      const selectedNames = selected.map(
        (id) =>
          group?.participants.find((participant) => participant.id === id)
            ?.name || id,
      );
      setSelected([]);
      setFeedback(
        response.message ||
          `${selectedNames[0]} and ${selectedNames[1]} are now blocked from gifting to each other.`,
      );
    } catch (caught) {
      setError(caught.message);
    }
  }
  async function blockCircle(
    orderedIds: string[],
    label: string,
    drawDate: string,
  ) {
    try {
      const response = await blockCircleMutation.mutateAsync({
        orderedIds,
        label: label || undefined,
        drawDate: drawDate || undefined,
      });
      setFeedback(
        response.message || "The circle was added to the blocked history.",
      );
    } catch (caught) {
      setError(caught.message);
    }
  }
  async function unblockPair(firstId: string, secondId: string) {
    try {
      await unblockPairMutation.mutateAsync({ firstId, secondId });
      setFeedback("The blocked pair has been removed.");
    } catch (caught) {
      setError(caught.message);
    }
  }
  async function unblockCircle(circleHash: string) {
    try {
      const response = await unblockCircleMutation.mutateAsync(circleHash);
      setFeedback(response.message || "The blocked circle has been removed.");
    } catch (caught) {
      setError(caught.message);
    }
  }
  async function removeParticipant(participantId: string, name: string) {
    if (!window.confirm(`Remove ${name} so they can join again?`)) return;
    try {
      await removeParticipantMutation.mutateAsync(participantId);
      setSelected((current) => current.filter((id) => id !== participantId));
    } catch (caught) {
      setError(caught.message);
    }
  }
  function toggle(id) {
    setSelected((current) =>
      current.includes(id)
        ? current.filter((value) => value !== id)
        : [...current, id].slice(-2),
    );
  }
  if (!group)
    return (
      <div className="page narrow">
        <ErrorMessage
          message={error || groupQuery.error?.message || "Loading admin page…"}
        />
      </div>
    );
  return (
    <div className="page narrow">
      <section className="page-heading">
        <span className="eyebrow">Admin</span>
        <h1>{group.title}</h1>
        <p>
          Status:{" "}
          <span className={`status-badge status-${group.status}`}>
            {getStatusLabel(group.status)}
          </span>
        </p>
        <div className={`draw-status-banner draw-status-${group.status}`}>
          <span className="draw-status-icon" aria-hidden="true">
            {group.status === "active" ? "🎁" : "🎄"}
          </span>
          <div>
            <strong>
              {group.status === "active"
                ? "Assignments are ready"
                : "The draw is not started yet"}
            </strong>
            <p>
              {group.status === "active"
                ? "Everyone can now open the participant page to reveal their Secret Santa assignment."
                : "Keep inviting participants and configure pair or circle restrictions before starting."}
            </p>
          </div>
        </div>
      </section>
      <section className="panel">
        <h2>Participants</h2>
        <UserIdTable
          participants={group.participants}
          onRemove={
            group.status === "open"
              ? (participant) =>
                  removeParticipant(participant.id, participant.name)
              : undefined
          }
        />
      </section>
      <section className="panel restriction-panel">
        <h2>Gift restrictions</h2>
        <p className="help-text">
          Couples don't want to gift to each other also in a secret santa. We
          got you covered. Configure pair restrictions or block a previous
          year’s circle before the draw starts.
        </p>
        {group.status === "open" ? (
          <div className="admin-actions">
            <button
              className="secondary"
              onClick={() => setIsPairModalOpen(true)}
            >
              🎁 Block pair
            </button>
            <button
              className="secondary"
              onClick={() => setIsCircleModalOpen(true)}
              disabled={group.participants.length < 2}
            >
              ✨ Block circle
            </button>
          </div>
        ) : (
          <p className="locked-settings-note">
            Restrictions are locked because assignments have already been
            created.
          </p>
        )}
      </section>
      <section className="panel finalize-panel">
        <h2>
          {group.status === "active"
            ? "Secret Santa is ready"
            : "Finalize the draw"}
        </h2>
        <p className="help-text">
          {group.status === "active"
            ? "Everyone can now open the participant page to reveal their assignment."
            : `${group.participants.length} participant${group.participants.length === 1 ? " is" : "s are"} ready. Starting the draw creates the assignments and locks the restrictions.`}
        </p>
        <div className="finalize-actions">
          <button
            onClick={start}
            disabled={group.status === "active" || startGroup.isPending}
          >
            {group.status === "active"
              ? "✅ Assignments are ready"
              : startGroup.isPending
                ? "Creating assignments…"
                : "🎄 Start draw"}
          </button>
        </div>
      </section>
      <section className="panel invite-panel">
        <h2>Participant invite</h2>
        <p className="help-text">
          Generate a fresh invite link to share. Generating a new link
          invalidates the previous one.
        </p>
        <button className="secondary" onClick={generateInviteLink}>
          🔗 Generate invite link
        </button>
        {inviteUrl && (
          <div className="share-link">
            <code>{inviteUrl}</code>
            <CopyButton value={inviteUrl} />
          </div>
        )}
      </section>
      <NotificationToast
        message={feedback}
        tone="success"
        onDismiss={() => setFeedback("")}
      />
      <NotificationToast
        message={error}
        tone="error"
        onDismiss={() => setError("")}
      />
      <Modal
        isOpen={isPairModalOpen}
        title="Block a gifting pair"
        onClose={() => setIsPairModalOpen(false)}
      >
        <p className="help-text">
          Select exactly two participants. The restriction works in both
          directions.
        </p>
        <div className="blocked-pairs modal-blocked-pairs">
          <h3>Already blocked pairs</h3>
          {group.blocked_pairs && group.blocked_pairs.length > 0 ? (
            <ul>
              {group.blocked_pairs.map(([firstId, secondId]) => {
                const first = group.participants.find(
                  (participant) => participant.id === firstId,
                );
                const second = group.participants.find(
                  (participant) => participant.id === secondId,
                );
                return (
                  <li key={`${firstId}-${secondId}`}>
                    <span className="blocked-pair-names">
                      {first?.name || firstId} <span aria-hidden="true">↔</span>{" "}
                      {second?.name || secondId}
                    </span>
                    <button
                      className="table-action-button"
                      type="button"
                      onClick={() => unblockPair(firstId, secondId)}
                    >
                      Unblock
                    </button>
                  </li>
                );
              })}
            </ul>
          ) : (
            <p className="help-text">No pairs are blocked yet.</p>
          )}
        </div>
        <div className="select-list modal-select-list">
          {group.participants.map((participant) => (
            <label key={participant.id}>
              <input
                type="checkbox"
                checked={selected.includes(participant.id)}
                onChange={() => toggle(participant.id)}
              />
              {participant.name}
            </label>
          ))}
        </div>
        <div className="modal-actions">
          <button
            type="button"
            onClick={blockPair}
            disabled={selected.length !== 2}
          >
            Block selected pair
          </button>
        </div>
      </Modal>
      <BlockCircleModal
        isOpen={isCircleModalOpen}
        participants={group.participants}
        blockedCircles={group.blocked_circles || []}
        onClose={() => setIsCircleModalOpen(false)}
        onSubmit={(orderedIds, label, drawDate) =>
          blockCircle(orderedIds, label, drawDate)
        }
        onUnblock={unblockCircle}
      />
    </div>
  );
}
