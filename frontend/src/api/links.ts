import { apiRequest } from "@/api/client";
import type { LinkRead } from "@/types/api";

export async function createLink(url: string): Promise<LinkRead> {
  return apiRequest<LinkRead>("/api/v1/links", {
    method: "POST",
    body: JSON.stringify({ url }),
  });
}
