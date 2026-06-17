import { useEffect, useState } from "react";
import { getLinkStats } from "@/api/links";
import { InfinityIcon } from "@/components/InfinityIcon";
import type { LinkRead, LinkStats } from "@/types/api";

interface Props {
  link: LinkRead;
  onClose: () => void;
}

function Bar({ count, max }: { count: number; max: number }) {
  const pct = max > 0 ? Math.round((count / max) * 100) : 0;
  return (
    <div className="stats-bar-track">
      <div className="stats-bar-fill" style={{ width: `${pct}%` }} />
    </div>
  );
}

export function StatsModal({ link, onClose }: Props) {
  const [stats, setStats] = useState<LinkStats | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    getLinkStats(link.id)
      .then(setStats)
      .catch(() => setError(true));
  }, [link.id]);

  const maxDay = stats ? Math.max(...stats.clicks_by_day.map((d) => d.count), 1) : 1;

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal stats-modal" onClick={(e) => e.stopPropagation()}>
        <div className="stats-modal-header">
          <div>
            <a
              href={link.short_url}
              target="_blank"
              rel="noopener noreferrer"
              className="stats-modal-short"
            >
              {link.short_url}
            </a>
            <p className="stats-modal-original" title={link.original_url}>
              {link.original_url}
            </p>
          </div>
          <button className="modal-close" onClick={onClose} aria-label="Закрыть">✕</button>
        </div>

        {error && <p className="error" style={{ marginTop: 16 }}>Не удалось загрузить статистику</p>}

        {!stats && !error && <p className="stats-loading">Загрузка…</p>}

        {stats && (
          <>
            <div className="stats-summary">
              <div className="stats-summary-item">
                <span className="stats-summary-value">{stats.total_clicks}</span>
                <span className="stats-summary-label">кликов</span>
              </div>
              <div className="stats-summary-item">
                <span className="stats-summary-value">{stats.unique_ips}</span>
                <span className="stats-summary-label">уникальных</span>
              </div>
              <div className="stats-summary-item">
                <span className="stats-summary-value">
                  {link.expires_at
                    ? new Date(link.expires_at).toLocaleDateString("ru-RU")
                    : <InfinityIcon />}
                </span>
                <span className="stats-summary-label">истекает</span>
              </div>
            </div>

            {stats.clicks_by_day.length > 0 ? (
              <div className="stats-chart">
                <p className="stats-chart-title">Клики за 30 дней</p>
                <div className="stats-chart-rows">
                  {stats.clicks_by_day.map((d) => (
                    <div key={d.date} className="stats-chart-row">
                      <span className="stats-chart-date">{d.date.slice(5)}</span>
                      <Bar count={d.count} max={maxDay} />
                      <span className="stats-chart-count">{d.count}</span>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <p className="stats-empty">Переходов пока не было</p>
            )}
          </>
        )}
      </div>
    </div>
  );
}
