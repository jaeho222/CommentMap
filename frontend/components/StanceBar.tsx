import type { Summary } from "@/lib/api";

export default function StanceBar({ stances, className = "h-2.5" }: { stances: Summary["stances"]; className?: string }) {
  const { negative, neutral, positive } = stances;
  return (
    <div role="img" aria-label={`부정 ${negative}개, 중립 ${neutral}개, 긍정 ${positive}개`} className={`flex w-full gap-px ${className}`}>
      <span className="bg-neg" style={{ flexGrow: negative }} />
      <span className="bg-neu opacity-50" style={{ flexGrow: neutral }} />
      <span className="bg-pos" style={{ flexGrow: positive }} />
    </div>
  );
}
