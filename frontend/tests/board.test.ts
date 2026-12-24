import assert from "node:assert/strict";
import { test } from "node:test";
import { buildBoard, neighbours } from "../lib/board.ts";

const claim = (id: string, stance: "positive" | "negative" | "neutral", likes = 0) => ({
  id, stance, likes, text: id, comment_count: 1, buried: false, evidence: [],
});
const attack = (source: string, target: string) => ({ source, target, type: "attack" as const });

test("부정은 왼쪽, 긍정은 오른쪽에 두고 방향이 반대인 중복 선은 합친다", () => {
  const b = buildBoard([claim("n", "negative"), claim("p", "positive")], [attack("p", "n"), attack("n", "p")]);
  assert.deepEqual(b.links, [{ left: "n", right: "p" }]);
});

test("같은 편이거나 중립인 반박은 지도에 넣지 않는다", () => {
  const b = buildBoard([claim("n", "negative"), claim("m", "negative"), claim("z", "neutral")], [attack("n", "m"), attack("n", "z")]);
  assert.equal(b.left.length + b.right.length, 0);
});

test("자리가 모자라면 좋아요가 많은 충돌이 먼저 들어가고, 모든 의견은 선이 하나 이상 있다", () => {
  const claims = [claim("n1", "negative", 1), claim("n2", "negative", 9), claim("p1", "positive"), claim("p2", "positive")];
  const b = buildBoard(claims, [attack("n1", "p1"), attack("n2", "p2")], 1);
  assert.deepEqual(b.left.map((c) => c.id), ["n2"]);
  assert.ok(b.right.every((c) => b.links.some((l) => l.right === c.id)));
});

test("이어진 의견은 양방향으로 찾는다", () => {
  const claims = [claim("a", "negative"), claim("b", "positive")];
  assert.equal(neighbours("b", claims, [attack("a", "b")]).attack[0].id, "a");
});
