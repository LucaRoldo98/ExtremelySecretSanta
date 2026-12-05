import { useState } from "react";
import ErrorMessage from "./ErrorMessage";

export default function JoinForm({
  onJoin,
  loading = false,
}: {
  onJoin: (name: string) => Promise<void>;
  loading?: boolean;
}) {
  const [name, setName] = useState("");
  const [error, setError] = useState("");

  async function submit(event) {
    event.preventDefault();
    if (!name.trim()) return;
    try {
      await onJoin(name.trim());
    } catch (caught) {
      setError(caught.message);
    }
  }

  return (
    <form className="stack" onSubmit={submit}>
      <label htmlFor="name">Your name</label>
      <input
        id="name"
        value={name}
        onChange={(event) => setName(event.target.value)}
        placeholder="Jane Doe"
        maxLength={100}
        required
      />
      <ErrorMessage message={error} />
      <button disabled={loading}>
        {loading ? "Joining…" : "Join the draw"}
      </button>
    </form>
  );
}
