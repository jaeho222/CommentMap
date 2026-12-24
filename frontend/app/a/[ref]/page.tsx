import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { cache } from "react";
import ClaimList from "@/components/ClaimList";
import DebateBoard from "@/components/DebateBoard";
import Progress from "@/components/Progress";
import { fromApi, type Analysis, type Status } from "@/lib/api";

type Props = { params: Promise<{ ref: string }> };
const load = cache((ref: string) => fromApi<Analysis>(`/analyses/${encodeURIComponent(ref)}`));

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const data = await load((await params).ref);
  return { title: data?.topic || "댓글 분석" };
}

export default async function Page({ params }: Props) {
  const { ref } = await params;
  const data = await load(ref);
  if (!data) notFound();

  if (data.status !== "done") {
    const status = await fromApi<Status>(`/analyses/${data.id}/status`);
    return <main className="mx-auto max-w-6xl px-5 py-10">{status && <Progress initial={status} />}</main>;
  }

  const buried = data.claims.filter((c) => c.buried);
  return (
    <main className="mx-auto max-w-6xl px-5 pb-24">
      <h1 className="mt-6 text-4xl leading-tight font-extrabold tracking-tight">{data.topic}</h1>
      <p className="mt-3 max-w-3xl text-mute">
        <a href={`https://www.youtube.com/watch?v=${data.video_id}`} className="underline underline-offset-4 hover:text-ink">
          {data.video_title || "유튜브에서 원본 영상 보기"}
        </a>
      </p>
      <p className="mt-1 text-mute">
        댓글 {data.comment_count}개, 의견 {data.claim_count}개
      </p>
      <div className="mt-10">
        <DebateBoard claims={data.claims} relations={data.relations} />
      </div>
      {buried.length > 0 && (
        <section className="mt-16">
          <h2 className="text-2xl font-extrabold">인기 댓글만 봤다면 놓쳤을 의견</h2>
          <p className="mt-1 text-mute">댓글 3개 이상에서 되풀이됐지만, 좋아요 상위 30% 댓글에는 나오지 않았어요.</p>
          <ul className="mt-4 grid gap-x-8 sm:grid-cols-2">
            {buried.map((c) => (
              <li key={c.id} className="border-t-2 border-ink py-4">
                <p className="text-lg font-bold">{c.text}</p>
                <p className="mt-1 text-sm text-mute">
                  댓글 {c.comment_count}개, 좋아요 {c.likes}
                </p>
              </li>
            ))}
          </ul>
        </section>
      )}
      <ClaimList claims={data.claims} />
    </main>
  );
}
