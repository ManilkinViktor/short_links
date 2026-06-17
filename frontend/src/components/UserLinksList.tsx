import { useState } from "react";
import { deleteLink } from "@/api/links";
import { StatsModal } from "@/components/StatsModal";
import type { LinkRead } from "@/types/api";

interface Props {
  links: LinkRead[];
  loading: boolean;
  onRemove: (id: string) => void;
}

interface RowProps {
  link: LinkRead;
  onStats: (link: LinkRead) => void;
  onRemove: (id: string) => void;
}

function LinkRow({ link, onStats, onRemove }: RowProps) {
  const [deleting, setDeleting] = useState(false);

  async function handleDelete(e: React.MouseEvent) {
    e.stopPropagation();
    setDeleting(true);
    await deleteLink(link.id).catch(() => null);
    onRemove(link.id);
  }

  return (
    <li className="user-link-row">
      <div
        className="user-link-main"
        onClick={() => onStats(link)}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => e.key === "Enter" && onStats(link)}
      >
        <span className="user-link-short">{link.short_url}</span>
        <span className="user-link-original">{link.original_url}</span>
      </div>

      <div className="user-link-sep" />

      <button className="user-link-stats" onClick={() => onStats(link)} tabIndex={-1}>
        Статистика
      </button>

      <div className="user-link-sep" />

      <button
        className="user-link-delete"
        onClick={handleDelete}
        disabled={deleting}
        aria-label="Удалить ссылку"
      >
        {deleting ? "…" : "✕"}
      </button>
    </li>
  );
}

export function UserLinksList({ links, loading, onRemove }: Props) {
  const [selected, setSelected] = useState<LinkRead | null>(null);

  if (loading) return <div className="user-links-skeleton" />;
  if (links.length === 0) return null;

  return (
    <>
      <section className="user-links">
        <h2 className="user-links-title">Ваши ссылки</h2>
        <ul className="user-links-list">
          {links.map((link) => (
            <LinkRow
              key={link.id}
              link={link}
              onStats={setSelected}
              onRemove={onRemove}
            />
          ))}
        </ul>
      </section>

      {selected && (
        <StatsModal link={selected} onClose={() => setSelected(null)} />
      )}
    </>
  );
}
