import { useState } from "react";
import type { LinkRead } from "@/types/api";

interface Props {
  link: LinkRead;
}

export function LinkCard({ link }: Props) {
  const [copied, setCopied] = useState(false);

  async function copy() {
    await navigator.clipboard.writeText(link.short_url);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  const expiresAt = link.expires_at
    ? new Date(link.expires_at).toLocaleDateString("ru-RU")
    : null;

  return (
    <div className="link-card">
      <div className="link-row">
        <a
          href={link.short_url}
          target="_blank"
          rel="noopener noreferrer"
          className="short-url"
        >
          {link.short_url}
        </a>
        <button onClick={copy} className="copy-btn">
          {copied ? "Скопировано!" : "Копировать"}
        </button>
      </div>
      <p className="original-url" title={link.original_url}>
        {link.original_url}
      </p>
      {expiresAt && <p className="expires">Истекает: {expiresAt}</p>}
    </div>
  );
}
