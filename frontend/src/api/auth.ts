import { apiRequest } from "@/api/client";
import type { UserRead } from "@/types/api";

export async function getMe(): Promise<UserRead> {
  return apiRequest<UserRead>("/api/v1/auth/me");
}

export async function getProviders(): Promise<{ google: boolean; github: boolean }> {
  return apiRequest("/api/v1/auth/providers");
}

export async function refreshToken(): Promise<void> {
  return apiRequest<void>("/api/v1/auth/refresh", { method: "POST" });
}

export async function logout(): Promise<void> {
  return apiRequest<void>("/api/v1/auth/logout", { method: "POST" });
}

export function googleLoginUrl(): string {
  return "/api/v1/auth/google";
}

export function githubLoginUrl(): string {
  return "/api/v1/auth/github";
}
