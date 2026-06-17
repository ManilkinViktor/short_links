import { useEffect, useState } from "react";
import { ApiError } from "@/api/client";
import { getMe, logout as apiLogout } from "@/api/auth";
import type { UserRead } from "@/types/api";

interface AuthState {
  user: UserRead | null;
  loading: boolean;
  logout: () => Promise<void>;
}

export function useAuth(): AuthState {
  const [user, setUser] = useState<UserRead | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getMe()
      .then(setUser)
      .catch((e) => {
        if (e instanceof ApiError && e.status === 401) {
          setUser(null);
        }
      })
      .finally(() => setLoading(false));
  }, []);

  async function logout() {
    await apiLogout().catch(() => null);
    setUser(null);
    window.location.href = "/";
  }

  return { user, loading, logout };
}
