export const SEEN_COOKIE = "seen_clash";

/** 접속할 때마다 다른 충돌로 시작한다. 바로 전에 본 것은 맨 뒤로 보낸다. */
export function heroOrder<T extends { id: string }>(items: T[], seen: string | undefined, random = Math.random): T[] {
  const out = [...items];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return [...out.filter((c) => c.id !== seen), ...out.filter((c) => c.id === seen)];
}
