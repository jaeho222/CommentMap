"use client";

export default function ErrorPage({ reset }: { reset: () => void }) {
  return (
    <main className="mx-auto max-w-6xl px-5 py-16">
      <h1 className="text-3xl font-extrabold">분석 서버에 연결하지 못했어요</h1>
      <button onClick={reset} className="mt-6 h-12 bg-ink px-6 font-bold text-white">
        다시 불러오기
      </button>
    </main>
  );
}
