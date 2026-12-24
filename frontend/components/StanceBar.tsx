import type { Summary } from "@/lib/api";

/** 가운데를 기준으로 부정은 왼쪽, 긍정은 오른쪽으로 뻗는다. 지도와 같은 방향이다. */
export default function StanceBar({ stances, max }: { stances: Summary["stances"]; max: number }) {
  const { negative, positive, neutral } = stances;
  return (
    <div
      role="img"
      aria-label={`부정 ${negative}개, 긍정 ${positive}개, 중립 ${neutral}개`}
      className="grid grid-cols-2 items-center text-sm font-semibold tabular-nums"
    >
      <div className="flex items-center justify-end gap-2 border-r-2 border-ink py-1">
        <span className="text-neg">{negative}</span>
        <span className="h-4 bg-neg" style={{ width: `${(negative / max) * 75}%` }} />
      </div>
      <div className="flex items-center gap-2 py-1">
        <span className="h-4 bg-pos" style={{ width: `${(positive / max) * 75}%` }} />
        <span className="text-pos">{positive}</span>
      </div>
    </div>
  );
}
