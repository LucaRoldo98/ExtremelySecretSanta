import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import type { CreatedGroup } from "../api";
import ErrorMessage from "../components/ErrorMessage";
import CopyButton from "../components/CopyButton";

export default function HomePage() {
  const [title, setTitle] = useState("");
  const [created, setCreated] = useState<CreatedGroup | null>(null);
  const [error, setError] = useState("");

  async function create(event) {
    event.preventDefault();
    try {
      setCreated(await api.createGroup(title));
    } catch (caught) {
      setError(caught.message);
    }
  }

  return (
    <div className="page narrow">
      <section className="hero">
        <span className="eyebrow">Draw with all your friends and family</span>
        <h1>Secret Santa 🎅🏻</h1>
        <p>
          Create a private group, invite your friends, and let the draw take
          care of itself, without anyone missing out on it just to organise.
        </p>
      </section>
      <section className="panel">
        <h2>Create a group</h2>
        <form className="stack" onSubmit={create}>
          <label htmlFor="title">Group name</label>
          <input
            id="title"
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            placeholder="Friends 2026"
            required
          />
          <ErrorMessage message={error} />
          <button>Create group</button>
        </form>
      </section>
      {created && (
        <section className="panel success-panel">
          <h2>{created.title} is ready</h2>
          <p>Save the admin link. It will not be shown again.</p>
          <div className="share-link">
            <code>{`${window.location.origin}/admin/${created.group_id}?token=${created.admin_token}`}</code>
            <CopyButton
              value={`${window.location.origin}/admin/${created.group_id}?token=${created.admin_token}`}
            />
          </div>
          <p>Share this invite link with participants:</p>
          <div className="share-link">
            <code>{`${window.location.origin}/groups/${created.group_id}?token=${created.invite_token}`}</code>
            <CopyButton
              value={`${window.location.origin}/groups/${created.group_id}?token=${created.invite_token}`}
            />
          </div>
          <Link
            className="button secondary"
            to={`/admin/${created.group_id}?token=${created.admin_token}`}
          >
            Open admin page
          </Link>
        </section>
      )}
    </div>
  );
}
