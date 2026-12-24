import Link from "next/link";
import { connection } from "next/server";
import ClashHero from "@/components/ClashHero";
import MyAnalyses from "@/components/MyAnalyses";
import StanceBar from "@/components/StanceBar";
import Thumb from "@/components/Thumb";
import { fromApi, type Clash, type Summary } from "@/lib/api";
import { verdict } from "@/lib/verdict";

// 첫 화면에 크게 거는 말은 사람이 고른다. 비하 표현이나 정치 구호가 자동으로 걸리지 않게 하려는 것.
const FRONT = ["iphone_18_pro", "real_estate_flattening", "newjeans_return", "samsung_hynix_stock"];

export default async function Home() {
  await connection();
  const [topics, clashes] = await Promise.all([fromApi<Summary[]>("/analyses"), fromApi<Clash[]>("/clashes")]);
  const bySlug = new Map((clashes ?? []).map((c) => [c.slug, c]));
  const front = FRONT.flatMap((slug) => bySlug.get(slug) ?? []);

  return (
    <main>
      {front.length > 0 && <ClashHero clashes={front} />}
      <div className="mx-auto max-w-[1180px] px-4 pt-8 pb-16">
        <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
          <h2 className="text-lg font-bold">분석한 댓글창 {topics?.length ?? 0}곳</h2>
          <p className="flex gap-4 text-sm">
            <span><i className="mr-1.5 inline-block h-2.5 w-2.5 bg-neg" />부정</span>
            <span><i className="mr-1.5 inline-block h-2.5 w-2.5 bg-neu opacity-50" />중립</span>
            <span><i className="mr-1.5 inline-block h-2.5 w-2.5 bg-pos" />긍정</span>
          </p>
        </div>
        <ul className="mt-2 grid border-t border-ink md:grid-cols-2 md:gap-x-10">
          {topics?.map((t) => {
            const clash = bySlug.get(t.slug ?? "");
            return (
              <li key={t.id} className="border-b border-line">
                <Link href={`/a/${t.slug}`} className="group flex gap-4 py-4">
                  <Thumb videoId={t.video_id} className="w-32 self-start sm:w-40" />
                  <span className="min-w-0 flex-1">
                    <span className="block text-[17px] leading-snug font-bold group-hover:underline">{t.topic}</span>
                    <span className="block text-[13px] text-mute">
                      {verdict(t.stances)}. 댓글 {t.comment_count}개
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
