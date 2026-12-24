import type { Claim, Relation } from "./api";

export type Link = { left: string; right: string };
export type Board = { left: Claim[]; right: Claim[]; links: Link[] };

/**
 * 왼쪽(부정)과 오른쪽(긍정)에서 서로 직접 반박하는 의견을 고른다.
 * 여러 의견이 얽힌 쟁점을 먼저, 그다음 좋아요가 많은 충돌을 채우고, 선이 덜 엉키게 상대편의 평균 위치로 오른쪽을 정렬한다.
 */
export function buildBoard(claims: Claim[], relations: Relation[], perSide = 7): Board {
  const byId = new Map(claims.map((c) => [c.id, c]));
  const clashes = new Map<string, Link & { weight: number }>();

  for (const r of relations) {
    if (r.type !== "attack") continue;
    const a = byId.get(r.source);
    const b = byId.get(r.target);
    if (!a || !b) continue;
    const [neg, pos] = a.stance === "negative" ? [a, b] : [b, a];
    if (neg.stance !== "negative" || pos.stance !== "positive") continue;
    clashes.set(`${neg.id}|${pos.id}`, { left: neg.id, right: pos.id, weight: neg.likes + pos.likes });
  }

  const degree = new Map<string, number>();
  for (const c of clashes.values()) {
    for (const id of [c.left, c.right]) degree.set(id, (degree.get(id) ?? 0) + 1);
  }
  // 한 번만 부딪친 의견보다 여러 번 부딪친 의견이 쟁점에 가깝다. 좋아요는 log로 눌러 한 댓글이 독점하지 않게 한다.
  for (const c of clashes.values()) {
    c.weight = 2 * (degree.get(c.left)! + degree.get(c.right)! - 2) + Math.log2(1 + c.weight);
  }

  const left = new Set<string>();
  const right = new Set<string>();
  for (const c of [...clashes.values()].sort((x, y) => y.weight - x.weight)) {
    if (left.size + (left.has(c.left) ? 0 : 1) > perSide) continue;
    if (right.size + (right.has(c.right) ? 0 : 1) > perSide) continue;
    left.add(c.left);
    right.add(c.right);
  }

  const links = [...clashes.values()]
    .filter((c) => left.has(c.left) && right.has(c.right))
    .map(({ left, right }) => ({ left, right }));

  const leftClaims = [...left].map((id) => byId.get(id)!).sort((a, b) => b.likes - a.likes);
  const row = new Map(leftClaims.map((c, i) => [c.id, i]));
  const center = (id: string) => {
    const rows = links.filter((l) => l.right === id).map((l) => row.get(l.left)!);
    return rows.reduce((a, b) => a + b, 0) / rows.length;
  };
  const rightClaims = [...right].map((id) => byId.get(id)!).sort((a, b) => center(a.id) - center(b.id));

  return { left: leftClaims, right: rightClaims, links };
}

/** 한 의견과 이어진 의견들. 지도에 안 보이는 것까지 모두 포함한다. */
export function neighbours(id: string, claims: Claim[], relations: Relation[]) {
  const byId = new Map(claims.map((c) => [c.id, c]));
  const out = { attack: new Map<string, Claim>(), support: new Map<string, Claim>() };
  for (const r of relations) {
    if (r.type === "related") continue;
    const other = r.source === id ? r.target : r.target === id ? r.source : null;
    const claim = other && byId.get(other);
    if (claim) out[r.type].set(claim.id, claim);
  }
  return { attack: [...out.attack.values()], support: [...out.support.values()] };
}
