"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";
import { api } from "@/lib/api-client";
import { cn } from "@/lib/utils";

const NAV = [
  { href: "/schedule", label: "일일 시간표" },
  { href: "/supplements", label: "내 영양제" },
  { href: "/interactions", label: "상호작용 분석" },
];

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (!api.isAuthenticated) router.replace("/login");
  }, [router]);

  return (
    <div className="grid grid-cols-[220px_1fr] min-h-screen">
      <aside className="bg-white border-r border-line p-4 flex flex-col">
        <div className="text-sage font-extrabold text-lg px-2 py-3">
          supple-sync
        </div>
        <nav className="flex flex-col gap-1 mt-2">
          {NAV.map((item) => {
            const active = pathname?.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "px-3 py-2 rounded-btn font-medium",
                  active ? "bg-sage text-white" : "text-ink-2 hover:bg-bg-2",
                )}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>
        <div className="mt-auto pt-4 border-t border-line">
          <Link
            href="/settings"
            className="text-sm text-muted px-3 py-2 block hover:text-ink"
          >
            설정
          </Link>
          <button
            onClick={() => {
              const rt = api.refreshToken;
              if (rt) api.post("/auth/logout", { refresh_token: rt });
              api.clearTokens();
              router.replace("/login");
            }}
            className="text-sm text-muted px-3 py-2 block hover:text-ink text-left w-full"
          >
            로그아웃
          </button>
        </div>
      </aside>
      <main className="p-8 max-w-[1280px]">{children}</main>
    </div>
  );
}
