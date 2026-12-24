import assert from "node:assert/strict";
import { test } from "node:test";
import { parseMine } from "../lib/mine.ts";
import { verdict } from "../lib/verdict.ts";

const v = (negative: number, positive: number) => verdict({ negative, positive, neutral: 0 });

test("한 줄 결론은 차이의 크기에 맞게 말한다", () => {
  assert.equal(v(69, 67), "긍정과 부정이 팽팽해요");
  assert.equal(v(20, 10), "부정 의견이 2배 많아요");
  assert.equal(v(10, 17), "긍정 의견이 1.7배 많아요");
  assert.equal(v(129, 7), "부정 의견이 압도적이에요");
  assert.equal(v(62, 0), "긍정 의견이 하나도 없어요");
  assert.equal(v(0, 0), "긍정이나 부정으로 나뉘는 의견이 없어요");
});

test("망가진 저장값은 버린다", () => {
  assert.deepEqual(parseMine("{oops"), []);
  assert.deepEqual(parseMine('[{"id":1},null,{"id":"a","label":"b","at":"c"}]'), [{ id: "a", label: "b", at: "c" }]);
});
