import { useState } from "react";
import { ApiError } from "@/api/client";
import { createLink } from "@/api/links";
import type { LinkRead } from "@/types/api";

export function useCreateLink(onCreated?: (link: LinkRead) => void) {
  const [link, setLink] = useState<LinkRead | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function create(url: string) {
    setLoading(true);
    setError(null);
    try {
      const result = await createLink(url);
      setLink(result);
      onCreated?.(result);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Неизвестная ошибка");
    } finally {
      setLoading(false);
    }
  }

  return { link, error, loading, create };
}
