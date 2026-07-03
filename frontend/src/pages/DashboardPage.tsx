import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ApiError } from "@/api/client";
import { deleteLink, listLinks } from "@/api/links";
import { InfinityIcon } from "@/components/InfinityIcon";
import { StatsModal } from "@/components/StatsModal";
import type { LinkRead } from "@/types/api";

interface LinkRowProps {
  link: LinkRead;
  onDelete: (id: string) => void;
  onStats: (link: LinkRead) => void;
}

function LinkRow({ link, onDelete, onStats }: LinkRowProps) {
  const [deleting, setDeleting] = useState(false);

  async function handleDelete() {
    setDeleting(true);
    await deleteLink(link.id).catch(() => null);
    onDelete(link.id);
  }

  return (
    <tr>
      <td data-label="Короткая ссылка">
        <a href={link.short_url} target="_blank" rel="noopener noreferrer" className="short-url">
          {link.short_url}
        </a>
      </td>
      <td data-label="Оригинал" className="original-url" title={link.original_url}>
        {link.original_url.length > 60 ? link.original_url.slice(0, 60) + "…" : link.original_url}
      </td>
      <td data-label="Истекает">
        {link.expires_at ? new Date(link.expires_at).toLocaleDateString("ru-RU") : <InfinityIcon />}
      </td>
      <td data-label="Действия">
        <button onClick={() => onStats(link)} className="action-btn">Статистика</button>
        <button onClick={handleDelete} disabled={deleting} className="action-btn action-btn--danger">
          {deleting ? "…" : "Удалить"}
        </button>
      </td>
    </tr>
  );
}

export function DashboardPage() {
  const navigate = useNavigate();
  const [links, setLinks] = useState<LinkRead[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState<LinkRead | null>(null);

  useEffect(() => {
    listLinks()
      .then(setLinks)
      .catch((e) => {
        if (e instanceof ApiError && e.status === 401) navigate("/");
        else setError("Не удалось загрузить ссылки");
      })
      .finally(() => setLoading(false));
  }, [navigate]);

  return (
    <main className="container container--wide">
      <h1 className="title">Мои ссылки</h1>

      {loading && <p>Загрузка…</p>}
      {error && <p className="error">{error}</p>}

      {!loading && links.length === 0 && !error && (
        <p className="subtitle">У вас ещё нет ссылок. <a href="/">Создать первую?</a></p>
      )}

      {links.length > 0 && (
        <table className="links-table">
          <thead>
            <tr>
              <th>Короткая ссылка</th>
              <th>Оригинал</th>
              <th>Истекает</th>
              <th>Действия</th>
            </tr>
          </thead>
          <tbody>
            {links.map((link) => (
              <LinkRow
                key={link.id}
                link={link}
                onDelete={(id) => setLinks((prev) => prev.filter((l) => l.id !== id))}
                onStats={setSelected}
              />
            ))}
          </tbody>
        </table>
      )}

      {selected && <StatsModal link={selected} onClose={() => setSelected(null)} />}
    </main>
  );
}
