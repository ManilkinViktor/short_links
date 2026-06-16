import { useState, type FormEvent } from "react";

interface Props {
  onSubmit: (url: string) => void;
  loading: boolean;
}

export function LinkForm({ onSubmit, loading }: Props) {
  const [url, setUrl] = useState("");

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    const trimmed = url.trim();
    if (trimmed) onSubmit(trimmed);
  }

  return (
    <form onSubmit={handleSubmit} className="link-form">
      <input
        type="url"
        value={url}
        onChange={(e) => setUrl(e.target.value)}
        placeholder="https://example.com/very/long/url"
        required
        disabled={loading}
        className="url-input"
      />
      <button type="submit" disabled={loading || !url.trim()} className="submit-btn">
        {loading ? "Сокращаем…" : "Сократить"}
      </button>
    </form>
  );
}
