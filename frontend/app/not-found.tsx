import Link from "next/link";

export default function NotFound() {
  return (
    <main className="mx-auto max-w-6xl px-5 py-16">
      <h1 className="text-3xl font-extrabold">분석을 찾을 수 없어요</h1>
      <p className="mt-3">
        주소가 잘못됐거나 지워진 분석이에요. <Link href="/" className="font-bold underline underline-offset-4">다른 댓글창 보기</Link>
      </p>
    </main>
  );
}
