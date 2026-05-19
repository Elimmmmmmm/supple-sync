"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api-client";
import type { ProductPublic } from "@/lib/types";

export default function NewSupplementPage() {
  const router = useRouter();
  const [q, setQ] = useState("");
  const [results, setResults] = useState<ProductPublic[]>([]);
  const [selected, setSelected] = useState<ProductPublic | null>(null);
  const [doses, setDoses] = useState(1);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (q.length < 1) {
      setResults([]);
      return;
    }
    const t = setTimeout(async () => {
      try {
        const r = await api.get<{ items: ProductPublic[] }>(
          `/products/search?q=${encodeURIComponent(q)}&limit=10`,
        );
        setResults(r.items);
      } catch {
        setResults([]);
      }
    }, 200);
    return () => clearTimeout(t);
  }, [q]);

  async function handleAdd() {
    if (!selected) return;
    setSubmitting(true);
    try {
      await api.post("/me/supplements", {
        product_id: selected.id,
        doses_per_day: doses,
        preferred_timing: "auto",
      });
      router.push("/supplements");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="max-w-xl">
      <h1 className="text-2xl font-bold tracking-tight mb-6">영양제 추가</h1>

      <label className="block text-sm font-medium mb-1">제품명으로 검색</label>
      <input
        type="text"
        value={q}
        onChange={(e) => setQ(e.target.value)}
        placeholder="센트룸, 나우푸드, 오메가3..."
        className="w-full border border-line rounded-btn px-3 py-2 focus:outline-none focus:border-sage"
      />

      {results.length > 0 && (
        <div className="mt-2 border border-line rounded-card overflow-hidden">
          {results.map((p) => (
            <button
              key={p.id}
              onClick={() => setSelected(p)}
              className={`w-full text-left p-3 border-b border-line-2 last:border-0 hover:bg-sage-tint-2 ${selected?.id === p.id ? "bg-sage-tint" : ""}`}
            >
              <div className="font-semibold text-sm">{p.name}</div>
              <div className="text-xs text-muted">
                {p.brand} · {p.manufacturer ?? "-"}
              </div>
            </button>
          ))}
        </div>
      )}

      {selected && (
        <div className="mt-6 bg-sage-tint-2 border border-sage-tint rounded-card p-4">
          <div className="font-bold">{selected.name}</div>
          <div className="text-sm text-muted mt-0.5">
            {selected.brand} · 기본 {selected.default_doses_per_day}회/일
          </div>
          <div className="flex items-center gap-3 mt-4">
            <label className="text-sm text-muted">1일 복용 횟수</label>
            <input
              type="number"
              min={1}
              max={6}
              value={doses}
              onChange={(e) => setDoses(Number(e.target.value))}
              className="w-16 border border-line rounded px-2 py-1 text-sm"
            />
          </div>
        </div>
      )}

      <div className="flex gap-2 justify-end mt-6">
        <button
          onClick={() => router.back()}
          className="border border-line px-4 py-2 rounded-btn font-medium hover:bg-bg-2"
        >
          취소
        </button>
        <button
          onClick={handleAdd}
          disabled={!selected || submitting}
          className="bg-sage text-white px-4 py-2 rounded-btn font-medium hover:bg-sage-2 disabled:opacity-50"
        >
          {submitting ? "추가 중..." : "추가하기"}
        </button>
      </div>
    </div>
  );
}
