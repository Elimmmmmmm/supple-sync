"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { api, type ApiError } from "@/lib/api-client";
import type { LoginResponse } from "@/lib/types";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await api.post<LoginResponse>("/auth/login", {
        email,
        password,
      });
      api.setTokens(res.access_token, res.refresh_token);
      router.push("/schedule");
    } catch (err) {
      const e = err as ApiError;
      setError(e.message || "로그인에 실패했습니다.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen flex items-center justify-center px-6">
      <form
        onSubmit={handleSubmit}
        className="w-full max-w-sm bg-white border border-line rounded-card p-8"
      >
        <h1 className="text-2xl font-bold tracking-tight">로그인</h1>
        <p className="text-muted text-sm mt-1">supple-sync에 오신 것을 환영합니다.</p>

        <label className="block mt-6 text-sm font-medium">이메일</label>
        <input
          type="email"
          required
          autoComplete="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          className="mt-1 w-full border border-line rounded-btn px-3 py-2 focus:outline-none focus:border-sage"
        />

        <label className="block mt-4 text-sm font-medium">비밀번호</label>
        <input
          type="password"
          required
          autoComplete="current-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          className="mt-1 w-full border border-line rounded-btn px-3 py-2 focus:outline-none focus:border-sage"
        />

        {error && (
          <p className="text-sig-danger text-sm mt-3 bg-sig-danger-tint p-2 rounded">
            {error}
          </p>
        )}

        <button
          type="submit"
          disabled={loading}
          className="w-full mt-6 bg-sage text-white py-2.5 rounded-btn font-medium hover:bg-sage-2 disabled:opacity-50 transition"
        >
          {loading ? "로그인 중..." : "로그인"}
        </button>

        <p className="text-center text-sm text-muted mt-4">
          처음이신가요?{" "}
          <Link href="/signup" className="text-sage font-medium hover:underline">
            가입하기
          </Link>
        </p>
      </form>
    </main>
  );
}
