"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import type { Clash } from "@/lib/api";
import { SEEN_COOKIE } from "@/lib/hero";
import Thumb from "./Thumb";

function Sign({ side, label }: { side: Clash["negative"]; label: string }) {
  return (
    <>
      <span className="block font-voice text-[clamp(1.9rem,4.4vw,3.6rem)] leading-[1.14] text-balance">{side.text}</span>
      <span className="mt-3 block text-sm font-semibold">
        {label} 의견 {side.basis}개를 줄인 말
      </span>
    </>
  );
}

export default function ClashHero({ clashes }: { clashes: Clash[] }) {
  const [turn, setTurn] = useState(0);
  const now = clashes[turn % clashes.length];
  const moved = turn > 0;

  useEffect(() => {
    document.cookie = `${SEEN_COOKIE}=${now.id}; path=/; max-age=2592000; samesite=lax`;
  }, [now.id]);

  return (
    <section aria-label="댓글창에서 맞붙은 두 의견">
      <h1 className="sr-only">유튜브 댓글에서 맞부딪친 의견 보기</h1>
      <Link
        key={turn}
        href={`/a/${now.id}`}
        className="group block focus-visible:-outline-offset-4"
      >
        <span className="grid overflow-hidden md:grid-cols-2">
          <span className="flex min-h-40 items-center bg-neg px-5 py-7 text-neg-on md:min-h-72 md:justify-end md:pr-10 md:pl-[max(1rem,calc((100vw-1180px)/2+1rem))] md:text-right">
            <span className={moved ? "clash-left" : ""}>
              <Sign side={now.negative} label="부정" />
            </span>
          </span>
          <span className="flex min-h-40 items-center bg-pos px-5 py-7 text-pos-on md:min-h-72 md:pr-[max(1rem,calc((100vw-1180px)/2+1rem))] md:pl-10">
            <span className={moved ? "clash-right" : ""}>
              <Sign side={now.positive} label="긍정" />
            </span>
          </span>
        </span>
        <span className="mx-auto flex max-w-[1180px] items-center gap-3 px-4 pt-3 font-semibold">
          <Thumb videoId={now.video_id} className="w-16" />
          <span>
            <span className="group-hover:underline">{now.topic}</span>
            <span className="block text-sm font-normal text-mute">눌러서 이 댓글창의 분석 보기</span>
          </span>
        </span>
      </Link>
      <div className="border-b border-line">
        <div className="mx-auto max-w-[1180px] px-4 pt-2 pb-3 sm:-mt-10 sm:flex sm:justify-end sm:pt-0">
          <button
            onClick={() => setTurn(turn + 1)}
            className="h-10 w-full rounded-md border border-ink px-4 font-semibold hover:bg-panel sm:w-auto"
          >
            다른 주제 보기
          </button>
        </div>
      </div>
    </section>
  );
}
