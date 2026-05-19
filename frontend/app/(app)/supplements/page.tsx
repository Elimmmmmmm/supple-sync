"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { api } from "@/lib/api-client";
import type { SupplementPublic } from "@/lib/types";
import { categoryToBadgeClass, cn } from "@/lib/utils";

export default function SupplementsPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["supplements"],
    queryFn: () =>
      api.get<{ items: SupplementPublic[] }>("/me/supplements"),
  });

  if (isLoading) return <p className="text-muted">불러오는 중...</p>;

  const items = data?.items ?? [];

  return (
    <div>
      <div className="flex justify-between items-start mb-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">
            내 영양제{" "}
            <span className="text-muted font-medium text-base">{items.length}종</span>
          </h1>
          <p className="text-muted text-sm mt-1">
            한 번 등록하면 시간표가 자동 갱신됩니다.
          </p>
        </div>
        <Link
          href="/supplements/new"
          className="bg-sage text-white px-4 py-2 rounded-btn font-medium hover:bg-sage-2"
        >
          + 영양제 추가
        </Link>
      </div>

      {items.length === 0 ? (
        <div className="bg-white border border-dashed border-line rounded-card p-12 text-center">
          <p className="text-muted mb-4">
            아직 등록된 영양제가 없습니다.
          </p>
          <Link
            href="/supplements/new"
            className="inline-block bg-sage text-white px-5 py-2.5 rounded-btn font-medium hover:bg-sage-2"
          >
            첫 영양제 추가하기
          </Link>
        </div>
      ) : (
        <div className="grid grid-cols-3 gap-4">
          {items.map((s) => {
            const displayName = s.product?.name ?? s.custom_name ?? "이름 없음";
            const brand = s.product?.brand ?? "직접 입력";
            return (
              <div
                key={s.id}
                className="bg-white border border-line rounded-card p-4 relative"
              >
                <div className="text-xs text-muted font-semibold tracking-wide">
                  {brand}
                </div>
                <div className="font-bold mt-0.5">{displayName}</div>
                <div className="text-xs text-muted mt-0.5">
                  1일 {s.doses_per_day}회
                  {s.preferred_timing === "fasting" && " · 공복"}
                  {s.preferred_timing === "with_meal" && " · 식후"}
                </div>
                <div className="flex flex-wrap gap-1 mt-3">
                  {s.ingredients.slice(0, 4).map((pi) => (
                    <span
                      key={pi.ingredient.slug}
                      className={cn(
                        "text-[11px] px-2 py-0.5 rounded-full font-semibold",
                        categoryToBadgeClass(pi.ingredient.category),
                      )}
                    >
                      {pi.ingredient.name_ko}
                    </span>
                  ))}
                  {s.ingredients.length > 4 && (
                    <span className="text-[11px] px-2 py-0.5 rounded-full bg-bg-2 text-muted font-semibold">
                      +{s.ingredients.length - 4}
                    </span>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
