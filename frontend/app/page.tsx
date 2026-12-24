import Link from "next/link";
import { connection } from "next/server";
import AnalyzeForm from "@/components/AnalyzeForm";
import DebateBoard from "@/components/DebateBoard";
import StanceBar from "@/components/StanceBar";
import { fromApi, type Analysis, type Summary } from "@/lib/api";

export default async function Home() {
  await connection();
  const topics = (await fromApi<Summary[]>("/analyses")) ?? [];
  const lead = topics[0] && (await fromApi<Analysis>(`/analyses/${topics[0].slug}`));
  const max = Math.max(1, ...topics.flatMap((t) => [t.stances.negative, t.stances.positive]));

  return (
    <main className="mx-auto max-w-6xl px-5 pb-24">
      <h1 className="mt-6 text-4xl leading-[1.15] font-extrabold tracking-tight sm:text-7xl">
        댓글창에서
        <br />
        누가 누구와 맞서고 있을까
      </h1>
      <div className="mt-8">
        <AnalyzeForm />
      </div>

      {lead && (
        <section className="mt-16">
          <h2 className="text-2xl font-extrabold">
            <Link href={`/a/${lead.slug}`} className="underline-offset-4 hover:underline">
              {lead.topic}
            </Link>
          </h2>
          <p className="mt-1 mb-6 text-mute">
            댓글 {lead.comment_count}개에서 찾은 의견 {lead.claim_count}개 중 정면으로 부딪친 것들이에요. 의견을 누르면 실제 댓글이 나와요.
          </p>
          <DebateBoard claims={lead.claims} relations={lead.relations} />
        </section>
      )}

      <section className="mt-20">
        <h2 className="text-2xl font-extrabold">분석한 댓글창 모두 보기</h2>
        <div className="mt-4 hidden grid-cols-[1fr_24rem] text-sm font-bold sm:grid">
          <span />
          <span className="grid grid-cols-2">
            <span className="pr-3 text-right text-neg">부정 의견 수</span>
            <span className="pl-3 text-pos">긍정 의견 수</span>
          </span>
        </div>
        <ul className="mt-2 border-t-2 border-ink">
          {topics.map((t) => (
            <li key={t.id} className="border-b border-line">
              <Link href={`/a/${t.slug}`} className="grid gap-2 py-4 hover:bg-wash sm:grid-cols-[1fr_24rem] sm:items-center">
                <span>
                  <span className="text-lg font-bold">{t.topic}</span>
                  <span className="block text-sm text-mute">
                    {t.category}, 댓글 {t.comment_count}개
                  </span>
                </span>
                <StanceBar stances={t.stances} max={max} />
              </Link>
            </li>
          ))}
        </ul>
        {topics.length === 0 && <p className="mt-4">아직 예시 분석이 없어요. 위에 영상 주소를 넣어 첫 분석을 시작하세요.</p>}
      </section>
    </main>
  );
}
