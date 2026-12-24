import assert from "node:assert/strict";
import { test } from "node:test";
import { PALETTES, pickPalette } from "../lib/palette.ts";

const rgb = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const luminance = (c: number[]) => {
  const [r, g, b] = c.map((v) => (v / 255 <= 0.04045 ? v / 255 / 12.92 : ((v / 255 + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const contrast = (a: number[], b: number[]) => {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
};
const over = (top: string, base: string, alpha: number) => rgb(top).map((v, i) => v * alpha + rgb(base)[i] * (1 - alpha));

test("어떤 색 짝이 나와도 글자가 읽힌다 (WCAG AA 4.5:1)", () => {
  for (const { id, neg, pos } of PALETTES) {
    for (const t of [neg, pos]) {
      const cases = {
        "면 위의 글자": contrast(rgb(t.on), rgb(t.bg)),
        "흰 바탕": contrast(rgb(t.ink), rgb("#ffffff")),
        "밝은 패널": contrast(rgb(t.ink), rgb("#f3f4f2")),
        "어두운 패널": contrast(rgb(t.inkDark), rgb("#222524")),
        // 논쟁 지도에서 좋아요 막대 위에 겹치는 글자
        "밝은 화면의 막대": contrast(rgb("#1d1f1e"), over(t.bg, "#ffffff", 0.55)),
        "어두운 화면의 막대": contrast(rgb("#f0f2f0"), over(t.bg, "#171918", 0.35)),
      };
      for (const [where, value] of Object.entries(cases)) assert.ok(value >= 4.5, `${id} ${t.bg} ${where}: ${value.toFixed(2)}`);
    }
  }
});

test("바로 전에 본 색 짝은 다시 나오지 않는다", () => {
  for (const p of PALETTES) for (const r of [0, 0.5, 0.999]) assert.notEqual(pickPalette(p.id, () => r).id, p.id);
  assert.ok(pickPalette(undefined));
});
