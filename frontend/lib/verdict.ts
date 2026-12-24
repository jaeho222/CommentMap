import type { Summary } from "./api";

/** 숫자를 한 문장으로. 차이가 작으면 어느 쪽이 많다고 말하지 않는다. */
export function verdict({ negative, positive }: Summary["stances"]): string {
  const total = negative + positive;
  if (total === 0) return "긍정이나 부정으로 나뉘는 의견이 없어요";
  if (positive === 0) return "긍정 의견이 하나도 없어요";
  if (negative === 0) return "부정 의견이 하나도 없어요";
  const [big, small, name] = negative > positive ? [negative, positive, "부정"] : [positive, negative, "긍정"];
  const ratio = big / small;
  if (ratio < 1.25) return "긍정과 부정이 팽팽해요";
  if (ratio >= 10) return `${name} 의견이 압도적이에요`;
  return `${name} 의견이 ${ratio.toFixed(1).replace(".0", "")}배 많아요`;
}
