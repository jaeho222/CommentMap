import Link from "next/link";

export default function NotFound() {
  return (
    <main className="mx-auto min-h-[60vh] max-w-[1180px] px-4 py-14">
      <h1 className="text-2xl font-bold">분석을 찾을 수 없어요</h1>
      <p className="mt-3">
        주소가 잘못됐거나 지워진 분석이에요. <Link href="/" className="font-bold underline underline-offset-4">다른 댓글창 보기</Link>
      </p>
    </main>
  );
}
