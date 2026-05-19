"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api-client";

export default function OnboardingPage() {
  const router = useRouter();
  useEffect(() => {
    if (!api.isAuthenticated) router.replace("/login");
  }, [router]);

  const [bf, setBf] = useState("07:00");
  const [lc, setLc] = useState("12:30");
  const [dn, setDn] = useState("19:00");
  const [bd, setBd] = useState("23:30");
  const [sens, setSens] = useState<"normal" | "sensitive" | "very_sensitive">(
    "normal",
  );
  const [saving, setSaving] = useState(false);

  async function handleNext() {
    setSaving(true);
    try {
      await api.patch("/me/profile", {
        breakfast_time: bf,
        lunch_time: lc,
        dinner_time: dn,
        bedtime: bd,
        stomach_sensitivity: sens,
      });
      router.push("/supplements/new");
    } finally {
      setSaving(false);
    }
  }

  return (
    <main className="min-h-screen flex items-center justify-center px-6">
      <div className="w-full max-w-xl">
        <div className="flex gap-1.5 mb-6">
          <div className="h-1 flex-1 rounded bg-sage" />
          <div className="h-1 flex-1 rounded bg-sage" />
          <div className="h-1 flex-1 rounded bg-line" />
          <div className="h-1 flex-1 rounded bg-line" />
        </div>
        <p className="text-sage text-xs font-bold tracking-widest">STEP 2 / 4</p>
        <h1 className="text-3xl font-extrabold mt-2 tracking-tight">
          하루의 기준 시간을 알려주세요
        </h1>
        <p className="text-muted mt-1">
          시간표는 식사·취침 시간에 맞춰 자동으로 짜집니다. 언제든 바꿀 수 있어요.
        </p>

        <div className="bg-white border border-line rounded-card p-5 mt-6">
          <div className="font-semibold text-sm">기상 / 식사 / 취침 시간</div>
          <div className="grid grid-cols-4 gap-2 mt-4">
            {[
              { label: "기상 / 아침", value: bf, set: setBf },
              { label: "점심", value: lc, set: setLc },
              { label: "저녁", value: dn, set: setDn },
              { label: "취침", value: bd, set: setBd },
            ].map((f) => (
              <label
                key={f.label}
                className="bg-bg-2 border border-line rounded-btn p-3 text-center"
              >
                <div className="text-xs text-muted">{f.label}</div>
                <input
                  type="time"
                  value={f.value}
                  onChange={(e) => f.set(e.target.value)}
                  className="text-lg font-bold mt-1 bg-transparent text-center w-full outline-none"
                />
              </label>
            ))}
          </div>
        </div>

        <div className="bg-white border border-line rounded-card p-5 mt-4">
          <div className="font-semibold text-sm">위장 민감도</div>
          <p className="text-muted text-xs mt-1">
            민감하면 공복 영양제를 자동으로 식후로 옮겨드려요.
          </p>
          <div className="flex gap-2 mt-3">
            {[
              { v: "normal", l: "보통" },
              { v: "sensitive", l: "민감한 편" },
              { v: "very_sensitive", l: "매우 민감" },
            ].map((o) => (
              <button
                key={o.v}
                onClick={() => setSens(o.v as typeof sens)}
                className={`px-3 py-1.5 rounded-full text-sm border ${
                  sens === o.v
                    ? "bg-ink text-white border-ink"
                    : "bg-white border-line text-ink-2 hover:bg-bg-2"
                }`}
              >
                {o.l}
              </button>
            ))}
          </div>
        </div>

        <div className="flex justify-end gap-2 mt-6">
          <button
            onClick={handleNext}
            disabled={saving}
            className="bg-sage text-white px-6 py-2.5 rounded-btn font-medium hover:bg-sage-2 disabled:opacity-50"
          >
            {saving ? "저장 중..." : "다음, 영양제 추가"}
          </button>
        </div>
      </div>
    </main>
  );
}
