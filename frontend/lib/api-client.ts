/**
 * supple-sync API 클라이언트.
 *
 * - access token은 메모리에만 보관 (XSS 안전성↑)
 * - refresh token은 httpOnly 쿠키로 두고 싶지만 Phase 1 단순화 위해 localStorage
 *   (Phase 4 공개 직전 httpOnly로 이관 필요)
 */

const BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

const ACCESS_KEY = "supple_sync_access";
const REFRESH_KEY = "supple_sync_refresh";

export type ApiError = {
  status: number;
  code: string;
  message: string;
};

class ApiClient {
  private accessToken: string | null = null;

  constructor() {
    if (typeof window !== "undefined") {
      this.accessToken = window.localStorage.getItem(ACCESS_KEY);
    }
  }

  setTokens(access: string, refresh: string) {
    this.accessToken = access;
    if (typeof window !== "undefined") {
      window.localStorage.setItem(ACCESS_KEY, access);
      window.localStorage.setItem(REFRESH_KEY, refresh);
    }
  }

  clearTokens() {
    this.accessToken = null;
    if (typeof window !== "undefined") {
      window.localStorage.removeItem(ACCESS_KEY);
      window.localStorage.removeItem(REFRESH_KEY);
    }
  }

  get refreshToken(): string | null {
    if (typeof window === "undefined") return null;
    return window.localStorage.getItem(REFRESH_KEY);
  }

  get isAuthenticated(): boolean {
    return this.accessToken !== null;
  }

  async request<T = unknown>(
    path: string,
    init: RequestInit = {},
    retry = true,
  ): Promise<T> {
    const headers = new Headers(init.headers);
    if (!headers.has("Content-Type") && init.body) {
      headers.set("Content-Type", "application/json");
    }
    if (this.accessToken) {
      headers.set("Authorization", `Bearer ${this.accessToken}`);
    }

    const res = await fetch(`${BASE_URL}${path}`, {
      ...init,
      headers,
    });

    if (res.status === 401 && retry && this.refreshToken) {
      const ok = await this.refresh();
      if (ok) return this.request<T>(path, init, false);
    }

    if (!res.ok) {
      let detail: { code?: string; message?: string } | string | null = null;
      try {
        const body = await res.json();
        detail = body?.detail ?? body?.error ?? body;
      } catch {
        // ignore
      }
      const err: ApiError = {
        status: res.status,
        code: typeof detail === "object" && detail ? detail.code ?? "ERROR" : "ERROR",
        message:
          typeof detail === "object" && detail
            ? detail.message ?? "요청 처리 중 오류가 발생했습니다."
            : res.statusText,
      };
      throw err;
    }

    if (res.status === 204) return undefined as T;
    return (await res.json()) as T;
  }

  async refresh(): Promise<boolean> {
    const refreshToken = this.refreshToken;
    if (!refreshToken) return false;
    try {
      const res = await fetch(`${BASE_URL}/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: refreshToken }),
      });
      if (!res.ok) {
        this.clearTokens();
        return false;
      }
      const data = (await res.json()) as {
        access_token: string;
        refresh_token: string;
      };
      this.setTokens(data.access_token, data.refresh_token);
      return true;
    } catch {
      this.clearTokens();
      return false;
    }
  }

  get<T = unknown>(path: string) {
    return this.request<T>(path, { method: "GET" });
  }
  post<T = unknown>(path: string, body?: unknown) {
    return this.request<T>(path, {
      method: "POST",
      body: body ? JSON.stringify(body) : undefined,
    });
  }
  patch<T = unknown>(path: string, body?: unknown) {
    return this.request<T>(path, {
      method: "PATCH",
      body: body ? JSON.stringify(body) : undefined,
    });
  }
  delete<T = unknown>(path: string) {
    return this.request<T>(path, { method: "DELETE" });
  }
}

export const api = new ApiClient();
