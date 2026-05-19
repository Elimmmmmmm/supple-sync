"use client";

import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api-client";
import type { ScheduleResponse } from "@/lib/types";
import { cn, severityToBadgeClass } from "@/lib/utils";

export default function SchedulePage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ["schedule", "current"],
    queryFn: () => api.get<ScheduleResponse>("/me/schedule/current"),
  });

  if (isLoading) return <p className="text-muted">불러오는 중...</p>;
  if (error) return <p className="text-sig-danger">오류: {(error as any).message}</p>;
  if (!data) return null;

  return (
    <div>
      <div className="flex justify-between items-start mb-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">일일 시간표</h1>
          <p className="text-muted text-sm mt-1">
            자동 배치된 슬롯입니다. 모든 정보는 참고용이며 의료적 자문이 아닙니다.
          </p>
        </div>
        <div className="flex gap-2 text-sm">
          <span className="px-3 py-1 bg-bg-2 rounded-full text-muted">
            총 {data.summary.total_doses}회
          </span>
          {data.summary.warnings > 0 && (
            <span className="px-3 py-1 bg-sig-warn-tint text-sig-warn rounded-full">
              주의 {data.summary.warnings}건
            </span>
          )}
          {data.summary.conflicts > 0 && (
            <span className="px-3 py-1 bg-sig-danger-tint text-sig-danger rounded-full">
              충돌 {data.summary.conflicts}건
            </span>
          )}
        </div>
      </div>

      <div
        className="grid gap-4"
        style={{
          gridTemplateColumns: `repeat(${data.slots.length}, minmax(0, 1fr))`,
        }}
      >
        {data.slots.map((slot) => (
          <div
            key={slot.key}
            className="bg-white border border-line rounded-card p-4 min-h-[300px]"
          >
            <div className="flex items-center gap-2 mb-4">
              <div className="w-8 h-8 rounded-btn bg-sage-tint flex items-center justify-center text-sage-2 font-bold text-sm">
                {slot.key.startsWith("morning_fasting")
                  ? "1"
                  : slot.key.startsWith("morning")
                    ? "2"
                    : slot.key.startsWith("lunch")
                      ? "L"
                      : slot.key.startsWith("dinner")
                        ? "3"
                        : "4"}
              </div>
              <div>
                <div className="font-bold text-sm">{slot.label}</div>
                <div className="text-xs text-muted">{slot.time}</div>
              </div>
            </div>

            {slot.items.length === 0 ? (
              <div className="text-xs text-muted-2 border border-dashed border-line-2 rounded p-3 text-center">
                이 슬롯에 배치된 영양제가 없습니다
              </div>
            ) : (
              slot.items.map((item) => (
                <div
                  key={item.id}
                  className={cn(
                    "border rounded-btn p-3 mb-2",
                    item.warnings.some((w) => w.severity === "danger")
                      ? "border-sig-danger bg-sig-danger-tint"
                      : item.warnings.some((w) => w.severity === "warning")
                        ? "border-[#F0D88A] bg-[#FFFAEB]"
                        : "border-line bg-bg-2",
                  )}
                >
                  <div className="font-semibold text-sm">{item.display_name}</div>
                  <div className="text-xs text-muted mt-1">
                    {item.ingredient_summary.slice(0, 3).join(" · ")}
                    {item.ingredient_summary.length > 3 &&
                      ` +${item.ingredient_summary.length - 3}`}
                  </div>
                  {item.warnings.length > 0 && (
                    <div className="mt-2 space-y-1">
                      {item.warnings.slice(0, 2).map((w) => (
                        <div
                          key={w.interaction_id}
                          className={cn(
                            "text-xs px-2 py-1 rounded",
                            severityToBadgeClass(w.severity),
                          )}
                        >
                          {w.advice_ko}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        ))}
      </div>

      <p className="text-muted-2 text-xs mt-8">
        본 정보는 영양학 데이터베이스(식약처, NIH ODS)를 참고한 일반적 가이드이며,
        의사·약사의 진단을 대신할 수 없습니다.
      </p>
    </div>
  );
}
