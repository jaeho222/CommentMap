"use client";

export default function ErrorPage({ reset }: { reset: () => void }) {
  return (
    <main className="mx-auto min-h-[60vh] max-w-[1180px] px-4 py-14">
      <h1 className="text-2xl font-bold">분석 서버에 연결하지 못했어요</h1>
      <button onClick={reset} className="mt-6 h-11 rounded-md bg-ink px-5 font-semibold text-paper">
        다시 불러오기
      </button>
    </main>
  );
}
