import { apiRequest } from "@/api/client";
import type { LinkRead, LinkStats } from "@/types/api";

export async function createLink(url: string): Promise<LinkRead> {
  return apiRequest<LinkRead>("/api/v1/links", {
    method: "POST",
    body: JSON.stringify({ url }),
  });
}

export async function listLinks(): Promise<LinkRead[]> {
  return apiRequest<LinkRead[]>("/api/v1/links");
}

export async function deleteLink(id: string): Promise<void> {
  return apiRequest<void>(`/api/v1/links/${id}`, { method: "DELETE" });
}

export async function getLinkStats(id: string): Promise<LinkStats> {
  return apiRequest<LinkStats>(`/api/v1/links/${id}/stats`);
}
