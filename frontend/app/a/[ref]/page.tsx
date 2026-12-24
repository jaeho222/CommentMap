import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { cache } from "react";
import ClaimList from "@/components/ClaimList";
import DebateBoard from "@/components/DebateBoard";
import Progress from "@/components/Progress";
import ShareButton from "@/components/ShareButton";
import StanceBar from "@/components/StanceBar";
import Thumb from "@/components/Thumb";
import VisitBeacon from "@/components/VisitBeacon";
import { fromApi, type Analysis, type Status } from "@/lib/api";
import { verdict } from "@/lib/verdict";

type Props = { params: Promise<{ ref: string }> };
const load = cache((ref: string) => fromApi<Analysis>(`/analyses/${encodeURIComponent(ref)}`));

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const data = await load((await params).ref);
  if (!data || data.status !== "done") return { title: "댓글 분석", robots: { index: false } };
  return {
    title: data.topic,
    description: `${verdict(data.stances)}. 댓글 ${data.comment_count}개에서 의견 ${data.claim_count}개를 찾았어요.`,
    robots: data.listed ? undefined : { index: false },
  };
}

export default async function Page({ params }: Props) {
  const { ref } = await params;
  const data = await load(ref);
  if (!data) notFound();

  if (data.status !== "done") {
    const status = await fromApi<Status>(`/analyses/${data.id}/status`);
    return <main className="mx-auto min-h-[60vh] max-w-[1180px] px-4 py-10">{status && <Progress initial={status} />}</main>;
  }

  const buried = data.claims.filter((c) => c.buried);
  const { negative, neutral, positive } = data.stances;
  return (
    <main className="mx-auto max-w-[1180px] px-4 pt-6 pb-16">
      {data.listed && <VisitBeacon id={data.id} />}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:gap-6">
        <a href={`https://www.youtube.com/watch?v=${data.video_id}`} aria-label="유튜브에서 원본 영상 보기" className="sm:w-64">
          <Thumb videoId={data.video_id} className="w-full" />
        </a>
        <div className="min-w-0 flex-1">
          <h1 className="font-voice text-3xl leading-tight sm:text-[2.5rem]">{verdict(data.stances)}</h1>
          <p className="mt-1.5 text-[17px] font-bold">{data.topic}</p>
          <p className="text-sm text-mute">{data.video_title}</p>
          <StanceBar stances={data.stances} className="mt-4 h-4" />
          <p className="mt-1.5 flex justify-between text-sm font-semibold">
            <span className="text-neg-ink">부정 {negative}</span>
            <span className="text-mute">중립 {neutral}</span>
            <span className="text-pos-ink">긍정 {positive}</span>
          </p>
        </div>
        <ShareButton title={`${data.topic}: ${verdict(data.stances)}`} />
      </div>

      <section className="mt-10">
        <h2 className="text-lg font-bold">정면으로 부딪친 의견</h2>
        <p className="mb-4 text-sm text-mute">
          댓글 {data.comment_count}개에서 의견 {data.claim_count}개를 찾았어요. 의견을 누르면 실제 댓글이 나와요.
        </p>
        <DebateBoard claims={data.claims} relations={data.relations} />
      </section>
      {buried.length > 0 && (
        <section className="mt-12">
          <h2 className="text-lg font-bold">인기 댓글만 봤다면 놓쳤을 의견</h2>
          <p className="text-sm text-mute">댓글 3개 이상에서 되풀이됐지만, 좋아요 상위 30% 댓글에는 나오지 않았어요.</p>
          <ul className="mt-3 border-t border-ink">
            {buried.map((c) => (
              <li key={c.id} className="flex flex-wrap items-baseline justify-between gap-x-4 border-b border-line py-2.5">
                <span className="font-semibold">{c.text}</span>
                <span className="text-sm text-mute">
                  댓글 {c.comment_count}개, 좋아요 {c.likes}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}
      <ClaimList claims={data.claims} />
    </main>
  );
}
