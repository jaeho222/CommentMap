"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import type { Status } from "@/lib/api";

const STEPS = [
  ["queued", "차례를 기다리는 중"],
  ["collect", "댓글 모으기"],
  ["extract", "댓글에서 의견 뽑기"],
  ["merge", "같은 의견 합치기"],
  ["stance", "긍정과 부정 나누기"],
  ["relate", "맞서는 의견 잇기"],
] as const;

export default function Progress({ initial }: { initial: Status }) {
  const router = useRouter();
  const [job, setJob] = useState(initial);
  const [offline, setOffline] = useState(false);

  useEffect(() => {
    if (job.status === "done") return router.refresh();
    if (job.status === "failed") return;
    const timer = setTimeout(async () => {
      try {
        const res = await fetch(`/api/analyses/${job.id}/status`);
        if (!res.ok) throw new Error();
        setOffline(false);
        setJob(await res.json());
      } catch {
        setOffline(true);
        setJob((j) => ({ ...j }));
      }
    }, 2000);
    return () => clearTimeout(timer);
  }, [job, router]);

  if (job.status === "failed") {
    return (
      <div role="alert" className="bg-neg-wash p-6">
        <h1 className="text-xl font-extrabold">분석을 끝내지 못했어요</h1>
        <p className="mt-2">{job.error}</p>
      </div>
    );
  }
  const now = STEPS.findIndex(([key]) => key === job.stage);
  return (
    <div>
      <h1 className="text-3xl font-extrabold">댓글을 분석하고 있어요</h1>
      <p className="mt-2 text-mute">이 페이지를 닫아도 분석은 계속돼요. 주소를 저장해 두면 다시 볼 수 있어요.</p>
      <ol className="mt-8 max-w-md" aria-live="polite">
        {STEPS.map(([key, label], i) => (
          <li
            key={key}
            aria-current={i === now ? "step" : undefined}
            className={`border-l-4 py-2.5 pl-4 ${i < now ? "border-ink" : i === now ? "border-ink bg-wash text-lg font-extrabold" : "border-line text-mute"}`}
          >
            {label}
          </li>
        ))}
      </ol>
      {offline && <p className="mt-4 font-semibold text-neg">연결이 끊겼어요. 다시 연결하는 중이에요.</p>}
    </div>
  );
}
