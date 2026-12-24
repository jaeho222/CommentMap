"use client";

import Link from "next/link";
import { useState } from "react";
import type { Clash } from "@/lib/api";
import Thumb from "./Thumb";

function Sign({ side, who }: { side: Clash["negative"]; who: "neg" | "pos" }) {
  return (
    <div className={who === "neg" ? "md:text-right" : ""}>
      <p className="font-voice text-[clamp(1.9rem,4.4vw,3.6rem)] leading-[1.14] text-balance">{side.text}</p>
      <p className="mt-3 text-sm font-semibold">
        {who === "neg" ? "부정" : "긍정"} 의견, 좋아요 {side.likes.toLocaleString("ko-KR")}
      </p>
    </div>
  );
}

export default function ClashHero({ clashes }: { clashes: Clash[] }) {
  const [turn, setTurn] = useState(0);
  const now = clashes[turn % clashes.length];
  const moved = turn > 0;
  return (
    <section aria-label="댓글창에서 맞붙은 두 의견">
      <h1 className="sr-only">유튜브 댓글에서 맞부딪친 의견 보기</h1>
      <div key={turn} aria-live="polite" className="grid overflow-hidden md:grid-cols-2">
        <div className="flex min-h-44 items-center bg-neg px-5 py-7 text-[#1d1f1e] md:min-h-80 md:justify-end md:pr-10 md:pl-[max(1rem,calc((100vw-1180px)/2+1rem))]">
          <div className={moved ? "clash-left" : ""}>
            <Sign side={now.negative} who="neg" />
          </div>
        </div>
        <div className="flex min-h-44 items-center bg-pos px-5 py-7 text-white md:min-h-80 md:pl-10 md:pr-[max(1rem,calc((100vw-1180px)/2+1rem))]">
          <div className={moved ? "clash-right" : ""}>
            <Sign side={now.positive} who="pos" />
          </div>
        </div>
      </div>
      <div className="border-b border-line">
        <div className="mx-auto flex max-w-[1180px] flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3">
          <Link href={`/a/${now.slug}`} className="flex min-w-0 flex-1 items-center gap-3 font-semibold hover:underline">
            <Thumb videoId={now.video_id} className="w-16" />
            <span>
              {now.topic} 영상 댓글에서 부딪친 두 의견
              <span className="block text-sm font-normal text-mute">이 댓글창의 의견 모두 보기</span>
            </span>
          </Link>
          <button onClick={() => setTurn(turn + 1)} className="h-10 rounded-md border border-ink px-4 font-semibold hover:bg-panel">
            다른 댓글창 보기
          </button>
        </div>
      </div>
    </section>
  );
}
