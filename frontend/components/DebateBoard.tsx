"use client";

import { useMemo, useState } from "react";
import { STANCE_LABEL, type Claim, type Relation } from "@/lib/api";
import { buildBoard, neighbours } from "@/lib/board";

const ROW = 68;

export default function DebateBoard({ claims, relations }: { claims: Claim[]; relations: Relation[] }) {
  const board = useMemo(() => buildBoard(claims, relations), [claims, relations]);
  const byId = useMemo(() => new Map(claims.map((c) => [c.id, c])), [claims]);
  const [picked, setPicked] = useState<string | null>(null);
  const [hovered, setHovered] = useState<string | null>(null);

  if (board.links.length === 0) {
    return (
      <p className="bg-panel p-6">
        긍정과 부정이 직접 맞부딪친 의견이 없어요. 한쪽으로 의견이 모인 댓글창이에요. 아래 목록에서 전체 의견을 볼 수 있어요.
      </p>
    );
  }

  // 처음에는 가장 많이 부딪친 의견을 펼쳐 둔다.
  const degree = (id: string) => board.links.filter((l) => l.left === id || l.right === id).length;
  const busiest = [...board.left, ...board.right].reduce((a, b) => (degree(b.id) > degree(a.id) ? b : a));
  const selected = byId.get(picked ?? busiest.id)!;
  const focus = hovered ?? selected.id;
  const near = new Set([focus]);
  for (const l of board.links) {
    if (l.left === focus) near.add(l.right);
    if (l.right === focus) near.add(l.left);
  }
  const height = Math.max(board.left.length, board.right.length) * ROW;
  const offset = (n: number) => (height - n * ROW) / 2;
  const y = (list: Claim[], id: string) => offset(list.length) + list.findIndex((c) => c.id === id) * ROW + ROW / 2;

  const maxLikes = Math.max(1, ...board.left.map((c) => c.likes), ...board.right.map((c) => c.likes));

  const column = (list: Claim[], side: "left" | "right") => (
    <ul style={{ paddingTop: offset(list.length) }}>
      {list.map((c) => {
        const tone =
          side === "left"
            ? "border-r-4 border-neg text-right"
            : "border-l-4 border-pos text-left";
        const bar = side === "left" ? "right-0 bg-neg" : "left-0 bg-pos";
        const on = near.has(c.id);
        return (
          <li key={c.id} style={{ height: ROW }} className="py-1">
            <button
              aria-pressed={selected.id === c.id}
              onClick={() => setPicked(c.id)}
              onMouseEnter={() => setHovered(c.id)}
              onMouseLeave={() => setHovered(null)}
              onFocus={() => setHovered(c.id)}
              onBlur={() => setHovered(null)}
              className={`relative h-full w-full px-2 text-[13px] leading-snug hover:bg-panel sm:px-3 sm:text-[15px] ${tone} ${
                selected.id === c.id ? "bg-panel font-bold" : ""
              }`}
            >
              {/* 막대 길이 = 좋아요. 차이가 커서 제곱근으로 줄인다. */}
              <span
                aria-hidden
                className={`absolute inset-y-0 transition-opacity ${bar} ${on ? "opacity-55 dark:opacity-35" : "opacity-20 dark:opacity-15"}`}
                style={{ width: `${Math.sqrt(c.likes / maxLikes) * 100}%` }}
              />
              <span className="relative line-clamp-3 sm:line-clamp-2">{c.text}</span>
            </button>
          </li>
        );
      })}
    </ul>
  );

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_20rem]">
      <div>
        <div className="grid grid-cols-[1fr_3.5rem_1fr] pb-2 text-sm font-bold sm:grid-cols-[1fr_9rem_1fr]">
          <span className="text-right text-neg-ink">부정</span>
          <span className="text-center font-normal text-mute">반박</span>
          <span className="text-pos-ink">긍정</span>
        </div>
        <div className="grid grid-cols-[1fr_3.5rem_1fr] sm:grid-cols-[1fr_9rem_1fr]">
          {column(board.left, "left")}
          <svg viewBox={`0 0 100 ${height}`} preserveAspectRatio="none" className="w-full" style={{ height }} aria-hidden>
            {board.links.map((l) => {
              const a = y(board.left, l.left);
              const b = y(board.right, l.right);
              const on = l.left === focus || l.right === focus;
              return (
                <path
                  key={`${l.left}-${l.right}`}
                  d={`M0 ${a} C45 ${a} 55 ${b} 100 ${b}`}
                  fill="none"
                  vectorEffect="non-scaling-stroke"
                  className={on ? "stroke-ink" : "stroke-line"}
                  strokeWidth={on ? 3 : 1.5}
                />
              );
            })}
          </svg>
          {column(board.right, "right")}
        </div>
        <p className="mt-3 text-sm text-mute">색이 칠해진 길이는 근거 댓글이 받은 좋아요예요.</p>
      </div>
      <ClaimPanel claim={selected} claims={claims} relations={relations} onPick={setPicked} />
    </div>
  );
}

function ClaimPanel(props: { claim: Claim; claims: Claim[]; relations: Relation[]; onPick: (id: string) => void }) {
  const { claim, claims, relations, onPick } = props;
  const near = neighbours(claim.id, claims, relations);
  const tone = { negative: "text-neg-ink", positive: "text-pos-ink", neutral: "text-mute" }[claim.stance];

  const list = (title: string, items: Claim[]) =>
    items.length > 0 && (
      <section className="mt-6">
        <h3 className="text-sm font-bold">
          {title} {items.length}개
        </h3>
        <ul className="mt-1">
          {items.slice(0, 5).map((c) => (
            <li key={c.id}>
              <button onClick={() => onPick(c.id)} className="py-1.5 text-left text-sm underline decoration-line underline-offset-4 hover:decoration-ink">
                {c.text}
              </button>
            </li>
          ))}
        </ul>
      </section>
    );

  return (
    <aside aria-live="polite" className="self-start rounded-md bg-panel p-5 lg:sticky lg:top-20">
      <p className={`text-sm font-bold ${tone}`}>
        {STANCE_LABEL[claim.stance]} 의견, 댓글 {claim.comment_count}개
      </p>
      <h2 className="mt-1 font-voice text-2xl leading-tight font-normal">{claim.text}</h2>
      <section className="mt-5">
        <h3 className="text-sm font-bold">근거가 된 실제 댓글</h3>
        <ul className="mt-2 space-y-3">
          {claim.evidence.map((e) => (
            <li key={e.text} className="border-l-2 border-ink pl-3 text-sm leading-relaxed">
              <span className="line-clamp-6 whitespace-pre-line">{e.text}</span>
              <span className="mt-0.5 block text-mute">좋아요 {e.likes.toLocaleString("ko-KR")}</span>
            </li>
          ))}
        </ul>
      </section>
      {list("맞서는 의견", near.attack)}
      {list("힘을 싣는 의견", near.support)}
    </aside>
  );
}
