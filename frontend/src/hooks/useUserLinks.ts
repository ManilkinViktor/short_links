import { useCallback, useEffect, useState } from "react";
import { ApiError } from "@/api/client";
import { listLinks } from "@/api/links";
import type { LinkRead } from "@/types/api";

interface UserLinksState {
  links: LinkRead[];
  loading: boolean;
  reload: () => void;
  prepend: (link: LinkRead) => void;
  remove: (id: string) => void;
}

export function useUserLinks(enabled: boolean): UserLinksState {
  const [links, setLinks] = useState<LinkRead[]>([]);
  const [loading, setLoading] = useState(false);
  const [tick, setTick] = useState(0);

  useEffect(() => {
    if (!enabled) return;
    setLoading(true);
    listLinks()
      .then(setLinks)
      .catch((e) => { if (!(e instanceof ApiError && e.status === 401)) throw e; })
      .finally(() => setLoading(false));
  }, [enabled, tick]);

  const reload = useCallback(() => setTick((n) => n + 1), []);

  const prepend = useCallback((link: LinkRead) => {
    setLinks((prev) => [link, ...prev]);
  }, []);

  const remove = useCallback((id: string) => {
    setLinks((prev) => prev.filter((l) => l.id !== id));
  }, []);

  return { links, loading, reload, prepend, remove };
}
