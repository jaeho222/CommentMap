"use client";

import { useState } from "react";
import { STANCE_LABEL, type Claim, type Stance } from "@/lib/api";

const STANCES: Stance[] = ["negative", "positive", "neutral"];
const DOT = { negative: "bg-neg", positive: "bg-pos", neutral: "bg-neu" };
const PAGE = 20;

export default function ClaimList({ claims }: { claims: Claim[] }) {
  const [stance, setStance] = useState<Stance | null>(null);
  const [query, setQuery] = useState("");
  const [limit, setLimit] = useState(PAGE);
  const q = query.trim().toLowerCase();
  const shown = claims
    .filter((c) => (!stance || c.stance === stance) && (!q || c.text.toLowerCase().includes(q) || c.evidence.some((e) => e.text.toLowerCase().includes(q))))
    .sort((a, b) => b.likes - a.likes);

  const tab = (value: Stance | null, label: string) => (
    <button
      key={label}
      aria-pressed={stance === value}
      onClick={() => { setStance(value); setLimit(PAGE); }}
      className={`h-9 rounded-md px-3 text-sm font-semibold ${stance === value ? "bg-ink text-paper" : "bg-panel hover:bg-line"}`}
    >
      {label}
    </button>
  );

  return (
    <section className="mt-12">
      <h2 className="text-lg font-bold">전체 의견</h2>
      <div className="mt-3 flex flex-wrap items-center gap-1">
        {tab(null, `모두 ${claims.length}`)}
        {STANCES.map((s) => tab(s, `${STANCE_LABEL[s]} ${claims.filter((c) => c.stance === s).length}`))}
        <input
          type="search"
          aria-label="의견과 댓글에서 찾기"
          placeholder="의견과 댓글에서 찾기"
          value={query}
          onChange={(e) => { setQuery(e.target.value); setLimit(PAGE); }}
          className="h-9 w-full rounded-md border border-mute bg-paper px-3 placeholder:text-mute sm:ml-auto sm:w-64"
        />
      </div>
      {shown.length === 0 && <p className="mt-6 text-mute">찾는 말이 들어간 의견이 없어요. 다른 말로 찾아보세요.</p>}
      <ul className="mt-4 border-t border-ink">
        {shown.slice(0, limit).map((c) => (
          <li key={c.id} className="border-b border-line">
            <details className="group">
              <summary className="grid cursor-pointer list-none grid-cols-[0.75rem_1fr_auto] items-baseline gap-3 py-2.5 hover:bg-panel">
                <span className={`h-3 w-3 self-center ${DOT[c.stance]}`} title={STANCE_LABEL[c.stance]} />
                <span className="font-semibold">{c.text}<span className="sr-only"> ({STANCE_LABEL[c.stance]})</span></span>
                <span className="text-sm text-mute tabular-nums">좋아요 {c.likes.toLocaleString("ko-KR")}</span>
              </summary>
              <ul className="space-y-2 pb-4 pl-6 text-sm leading-relaxed">
                {c.evidence.map((e) => <li key={e.text} className="whitespace-pre-line">{e.text}</li>)}
              </ul>
            </details>
          </li>
        ))}
      </ul>
      {shown.length > limit && (
        <button onClick={() => setLimit(limit + PAGE)} className="mt-4 h-11 w-full rounded-md border border-ink font-semibold hover:bg-panel">
          {shown.length - limit}개 더 보기
        </button>
      )}
    </section>
  );
}
