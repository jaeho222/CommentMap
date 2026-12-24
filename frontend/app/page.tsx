import Link from "next/link";
import { cookies } from "next/headers";
import { connection } from "next/server";
import ClashHero from "@/components/ClashHero";
import MyAnalyses from "@/components/MyAnalyses";
import StanceBar from "@/components/StanceBar";
import Thumb from "@/components/Thumb";
import { fromApi, type Clash, type Summary } from "@/lib/api";
import { isRecent, koreanDate } from "@/lib/date";
import { heroOrder, SEEN_COOKIE } from "@/lib/hero";
import { verdict } from "@/lib/verdict";

export default async function Home() {
  await connection();
  const [topics, clashes, jar] = await Promise.all([
    fromApi<Summary[]>("/analyses"),
    fromApi<Clash[]>("/clashes"),
    cookies(),
  ]);
  const byId = new Map((clashes ?? []).map((c) => [c.id, c]));
  const front = heroOrder(clashes ?? [], jar.get(SEEN_COOKIE)?.value);
  const recent = (topics ?? []).some((t) => isRecent(t.finished_at));

  return (
    <main>
      {front.length > 0 && <ClashHero clashes={front} />}
      <div className="mx-auto max-w-[1180px] px-4 pt-8 pb-16">
        <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-2">
          <div>
            <h2 className="text-xl font-bold">{recent ? "요즘 화제인 영상, AI 댓글 분석 예시" : "AI 댓글 분석 예시"}</h2>
            <p className="text-sm text-mute">
              영상마다 댓글을 모아 긍정과 부정으로 나눴어요. 제목을 누르면 분석 결과가 나와요.
            </p>
          </div>
          <p className="flex gap-4 text-sm">
            <span><i className="mr-1.5 inline-block h-2.5 w-2.5 bg-neg" />부정</span>
            <span><i className="mr-1.5 inline-block h-2.5 w-2.5 bg-neu opacity-50" />중립</span>
            <span><i className="mr-1.5 inline-block h-2.5 w-2.5 bg-pos" />긍정</span>
          </p>
        </div>
        <ul className="mt-2 grid border-t border-ink md:grid-cols-2 md:gap-x-10">
          {topics?.map((t) => {
            const clash = byId.get(t.id);
            return (
              <li key={t.id} className="border-b border-line">
                <Link href={`/a/${t.slug ?? t.id}`} className="group flex gap-4 py-4">
                  <Thumb videoId={t.video_id} className="w-32 self-start sm:w-40" />
                  <span className="min-w-0 flex-1">
                    <span className="block text-[17px] leading-snug font-bold group-hover:underline">{t.topic}</span>
                    <span className="block text-[13px] text-mute">
                      {verdict(t.stances)}. {t.finished_at && `${koreanDate(t.finished_at)} 기준`} 댓글 {t.comment_count}개
                      {t.origin === "trend" && `, 관심도 ${Math.round(t.interest)}`}
                    </span>
                    <StanceBar stances={t.stances} className="mt-2 h-2.5" />
                    {clash && (
                      <span className="mt-2 hidden text-[13px] leading-snug sm:block">
                        <span className="block truncate border-l-4 border-neg pl-2">{clash.negative.text}</span>
                        <span className="mt-1 block truncate border-l-4 border-pos pl-2">{clash.positive.text}</span>
                      </span>
                    )}
                  </span>
                </Link>
              </li>
            );
          })}
        </ul>
        <MyAnalyses />
      </div>
    </main>
  );
}
