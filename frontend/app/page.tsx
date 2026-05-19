import Link from "next/link";

export default function HomePage() {
  return (
    <main className="min-h-screen flex items-center justify-center px-6">
      <div className="max-w-xl text-center">
        <p className="text-sage font-bold tracking-widest text-xs">
          SUPPLE-SYNC
        </p>
        <h1 className="text-4xl font-extrabold mt-3 tracking-tight">
          내 영양제, 언제 먹어야 가장 효과적일까요
        </h1>
        <p className="text-muted mt-4 leading-relaxed">
          여러 영양제를 입력하면 성분 상호작용을 고려해 개인 시간표를 자동으로
          만들어드립니다. 의료적 자문이 아닌 일반 영양학 참고 정보입니다.
        </p>
        <div className="flex gap-3 justify-center mt-8">
          <Link
            href="/signup"
            className="bg-sage text-white px-6 py-3 rounded-btn font-medium hover:bg-sage-2 transition"
          >
            시작하기
          </Link>
          <Link
            href="/login"
            className="border border-line px-6 py-3 rounded-btn font-medium hover:bg-bg-2 transition"
          >
            로그인
          </Link>
        </div>
        <p className="text-muted-2 text-xs mt-10">
          본 정보는 의사·약사의 진단을 대신할 수 없습니다.
        </p>
      </div>
    </main>
  );
}
