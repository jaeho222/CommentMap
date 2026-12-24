const KST = "Asia/Seoul";

export const koreanDate = (iso: string) =>
  new Date(iso).toLocaleDateString("ko-KR", { month: "long", day: "numeric", timeZone: KST });

/** 오래된 예시를 "지금 화제"라고 부르지 않는다. */
export function isRecent(iso: string | null | undefined, now = Date.now()): boolean {
  return !!iso && now - Date.parse(iso) < 3 * 86_400_000;
}
