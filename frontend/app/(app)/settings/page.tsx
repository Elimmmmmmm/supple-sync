"use client";

import { useState, useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api-client";
import type { ProfileResponse } from "@/lib/types";

export default function SettingsPage() {
  const { data, refetch } = useQuery({
    queryKey: ["profile"],
    queryFn: () => api.get<ProfileResponse>("/me/profile"),
  });

  const [form, setForm] = useState<ProfileResponse | null>(null);
  useEffect(() => {
    if (data) setForm(data);
  }, [data]);

  if (!form) return <p className="text-muted">불러오는 중...</p>;

  async function save() {
    await api.patch("/me/profile", form);
    await refetch();
  }

  return (
    <div className="max-w-xl">
      <h1 className="text-2xl font-bold tracking-tight mb-6">설정</h1>

      <div className="bg-white border border-line rounded-card p-5">
        <h2 className="font-semibold">기준 시간</h2>
        <div className="grid grid-cols-4 gap-2 mt-3">
          {[
            { k: "breakfast_time", l: "아침" },
            { k: "lunch_time", l: "점심" },
            { k: "dinner_time", l: "저녁" },
            { k: "bedtime", l: "취침" },
          ].map((f) => (
            <label key={f.k} className="bg-bg-2 rounded-btn p-3 text-center">
              <div className="text-xs text-muted">{f.l}</div>
              <input
                type="time"
                value={(form as any)[f.k]}
                onChange={(e) =>
                  setForm({ ...form, [f.k]: e.target.value } as ProfileResponse)
                }
                className="text-lg font-bold mt-1 bg-transparent text-center w-full outline-none"
              />
            </label>
          ))}
        </div>
      </div>

      <div className="bg-white border border-line rounded-card p-5 mt-4">
        <h2 className="font-semibold">위장 민감도</h2>
        <div className="flex gap-2 mt-3">
          {[
            { v: "normal", l: "보통" },
            { v: "sensitive", l: "민감한 편" },
            { v: "very_sensitive", l: "매우 민감" },
          ].map((o) => (
            <button
              key={o.v}
              onClick={() =>
                setForm({
                  ...form,
                  stomach_sensitivity: o.v as ProfileResponse["stomach_sensitivity"],
                })
              }
              className={`px-3 py-1.5 rounded-full text-sm border ${
                form.stomach_sensitivity === o.v
                  ? "bg-ink text-white border-ink"
                  : "bg-white border-line text-ink-2 hover:bg-bg-2"
              }`}
            >
              {o.l}
            </button>
          ))}
        </div>
      </div>

      <button
        onClick={save}
        className="mt-6 bg-sage text-white px-6 py-2.5 rounded-btn font-medium hover:bg-sage-2"
      >
        저장
      </button>
    </div>
  );
}
