/**
 * 부정·긍정 색 짝. 접속할 때마다 하나를 골라 사이트 전체에 쓴다.
 * bg: 면 색, on: 그 위의 글자, ink: 흰 바탕에서 글자로 쓸 때, inkDark: 어두운 바탕에서 글자로 쓸 때
 * 빨강과 초록의 짝은 색각 이상이 있으면 구분하기 어려워 넣지 않는다.
 */
type Tone = { bg: string; on: string; ink: string; inkDark: string };
export type Palette = { id: string; neg: Tone; pos: Tone };

const DARK = "#1d1f1e";
const LIGHT = "#ffffff";

export const PALETTES: Palette[] = [
  {
    id: "red-blue",
    neg: { bg: "#d42a2a", on: LIGHT, ink: "#b81f1f", inkDark: "#ff8f8a" },
    pos: { bg: "#1f55d6", on: LIGHT, ink: "#1f55d6", inkDark: "#8fb2ff" },
  },
  {
    id: "yellow-violet",
    neg: { bg: "#ffc91f", on: DARK, ink: "#7a5600", inkDark: "#ffd456" },
    pos: { bg: "#5a35b5", on: LIGHT, ink: "#5a35b5", inkDark: "#bfa6ff" },
  },
  {
    id: "orange-navy",
    neg: { bg: "#ff8a24", on: DARK, ink: "#9a4600", inkDark: "#ffa95c" },
    pos: { bg: "#164f86", on: LIGHT, ink: "#164f86", inkDark: "#86bdf0" },
  },
  {
    id: "vermilion-teal",
    neg: { bg: "#c9400f", on: LIGHT, ink: "#b0380c", inkDark: "#ff9d75" },
    pos: { bg: "#00706d", on: LIGHT, ink: "#00706d", inkDark: "#5fcfc9" },
  },
  {
    id: "yellow-green",
    neg: { bg: "#ffc91f", on: DARK, ink: "#7a5600", inkDark: "#ffd456" },
    pos: { bg: "#0b6b4f", on: LIGHT, ink: "#0b6b4f", inkDark: "#62cda7" },
  },
];

export const PALETTE_COOKIE = "seen_palette";

/** 바로 전에 본 짝은 빼고 고른다. */
export function pickPalette(seen: string | undefined, random = Math.random): Palette {
  const rest = PALETTES.filter((p) => p.id !== seen);
  return rest[Math.floor(random() * rest.length)];
}

export function paletteVars({ neg, pos }: Palette): Record<string, string> {
  return {
    "--neg": neg.bg,
    "--neg-on": neg.on,
    "--neg-ink": `light-dark(${neg.ink}, ${neg.inkDark})`,
    "--pos": pos.bg,
    "--pos-on": pos.on,
    "--pos-ink": `light-dark(${pos.ink}, ${pos.inkDark})`,
  };
}
