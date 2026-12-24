"use client";

import Link from "next/link";
import { useMemo, useSyncExternalStore } from "react";
import { mineStore, parseMine, removeMine } from "@/lib/mine";

export default function MyAnalyses() {
  const raw = useSyncExternalStore(mineStore.subscribe, mineStore.snapshot, mineStore.serverSnapshot);
  const items = useMemo(() => parseMine(raw), [raw]);
  return (
    <section id="mine" className="mt-12 scroll-mt-20">
      <h2 className="text-lg font-bold">내 분석</h2>
      {items.length === 0 ? (
        <p className="mt-2 text-mute">맨 위 칸에 영상 주소를 붙여넣으면 분석 결과가 여기에 모여요. 이 브라우저에서만 보이고, 30일 뒤에 지워져요.</p>
      ) : (
        <ul className="mt-2 border-t border-ink">
          {items.map((m) => (
            <li key={m.id} className="flex items-center gap-3 border-b border-line">
              <Link href={`/a/${m.id}`} className="min-w-0 flex-1 truncate py-2.5 font-semibold hover:underline">
                {m.label}
              </Link>
              <time dateTime={m.at} className="text-sm text-mute">
                {new Date(m.at).toLocaleDateString("ko-KR", { month: "long", day: "numeric" })}
              </time>
              <button onClick={() => removeMine(m.id)} aria-label={`${m.label} 목록에서 빼기`} className="px-2 py-2 text-sm text-mute hover:text-ink">
                빼기
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
