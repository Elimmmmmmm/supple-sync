"use client";

import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api-client";
import { cn, severityToBadgeClass } from "@/lib/utils";

type Item = {
  interaction_id: string;
  type: string;
  severity: "info" | "warning" | "danger";
  ingredient_a_name: string;
  ingredient_b_name: string | null;
  advice_ko: string;
  source: string;
  affected_supplements: { id: number; name: string }[];
};

export default function InteractionsPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["interactions"],
    queryFn: () =>
      api.get<{ items: Item[]; summary: Record<string, number> }>(
        "/me/interactions",
      ),
  });

  if (isLoading) return <p className="text-muted">분석 중...</p>;
  const items = data?.items ?? [];
  const summary = data?.summary ?? {};

  return (
    <div>
      <div className="flex justify-between items-start mb-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">상호작용 분석</h1>
          <p className="text-muted text-sm mt-1">
            현재 등록된 영양제 사이에서 발견된 항목입니다. 모든 정보는 참고용이며
            의학적 자문이 아닙니다.
          </p>
        </div>
        <div className="flex gap-2 text-sm">
          <span className="px-3 py-1 bg-sig-info-tint text-sig-info rounded-full">
            권장 {summary.info ?? 0}
          </span>
          <span className="px-3 py-1 bg-sig-warn-tint text-sig-warn rounded-full">
            주의 {summary.warning ?? 0}
          </span>
          <span className="px-3 py-1 bg-sig-danger-tint text-sig-danger rounded-full">
            충돌 {summary.danger ?? 0}
          </span>
        </div>
      </div>

      {items.length === 0 ? (
        <div className="bg-white border border-line rounded-card p-8 text-center text-muted">
          아직 등록된 영양제가 없거나 상호작용이 없습니다.
        </div>
      ) : (
        <div className="space-y-3">
          {items.map((it) => (
            <div
              key={it.interaction_id}
              className="bg-white border border-line rounded-card p-5 grid grid-cols-[80px_1fr_120px] gap-5 items-center"
            >
              <div className="flex flex-col items-center gap-1">
                <div
                  className={cn(
                    "w-11 h-11 rounded-full flex items-center justify-center text-xl font-bold",
                    severityToBadgeClass(it.severity),
                  )}
                >
                  {it.severity === "danger"
                    ? "!"
                    : it.severity === "warning"
                      ? "!"
                      : it.type === "synergy"
                        ? "✓"
                        : "i"}
                </div>
                <div
                  className={cn(
                    "text-[11px] font-bold tracking-wider",
                    it.severity === "danger" && "text-sig-danger",
                    it.severity === "warning" && "text-sig-warn",
                    it.severity === "info" && "text-sig-info",
                  )}
                >
                  {it.severity === "danger"
                    ? "충돌"
                    : it.severity === "warning"
                      ? "주의"
                      : it.type === "synergy"
                        ? "권장"
                        : "정보"}
                </div>
              </div>

              <div>
                <div className="font-bold mb-1">
                  {it.ingredient_a_name}
                  {it.ingredient_b_name && (
                    <>
                      <span className="text-muted mx-2 font-medium">
                        {it.type === "synergy" ? "+" : "×"}
                      </span>
                      {it.ingredient_b_name}
                    </>
                  )}
                </div>
                <div className="text-sm text-ink-2 leading-relaxed">
                  {it.advice_ko}
                </div>
                <span className="inline-block mt-2 text-xs text-muted bg-bg-2 px-2 py-0.5 rounded-full">
                  출처: {it.source}
                </span>
              </div>

              <div className="text-xs text-right text-muted">
                {it.affected_supplements.slice(0, 2).map((s) => (
                  <div key={s.id}>{s.name}</div>
                ))}
                {it.affected_supplements.length > 2 && (
                  <div>+{it.affected_supplements.length - 2}개</div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      <p className="text-muted-2 text-xs mt-8">
        본 정보는 식약처·NIH ODS 등 영양학 데이터베이스를 참고한 일반적 가이드입니다.
        처방약 복용 중이거나 특정 질환이 있는 경우 반드시 의료 전문가와 상의하세요.
      </p>
    </div>
  );
}
