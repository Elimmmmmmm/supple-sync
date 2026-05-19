"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { api, type ApiError } from "@/lib/api-client";
import type { LoginResponse } from "@/lib/types";

export default function SignupPage() {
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
      await api.post("/auth/signup", { email, password });
      // 회원가입 후 즉시 로그인
      const res = await api.post<LoginResponse>("/auth/login", {
        email,
        password,
      });
      api.setTokens(res.access_token, res.refresh_token);
      router.push("/onboarding");
    } catch (err) {
      const e = err as ApiError;
      setError(e.message || "가입에 실패했습니다.");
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
        <h1 className="text-2xl font-bold tracking-tight">시작하기</h1>
        <p className="text-muted text-sm mt-1">
          이메일과 비밀번호 두 가지면 충분합니다.
        </p>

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
        <p className="text-muted-2 text-xs mt-1">
          10자 이상. 영문/숫자/특수문자 중 2종 이상 권장.
        </p>
        <input
          type="password"
          required
          minLength={10}
          autoComplete="new-password"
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
          {loading ? "가입 중..." : "가입 후 시작"}
        </button>

        <p className="text-center text-sm text-muted mt-4">
          이미 계정이 있으신가요?{" "}
          <Link href="/login" className="text-sage font-medium hover:underline">
            로그인
          </Link>
        </p>

        <p className="text-muted-2 text-xs mt-6 text-center">
          본 서비스는 의사·약사의 진단을 대신하지 않습니다.
        </p>
      </form>
    </main>
  );
}
