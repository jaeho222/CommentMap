import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { ImageResponse } from "next/og";
import { fromApi, type Analysis } from "@/lib/api";
import { buildBoard } from "@/lib/board";
import { verdict } from "@/lib/verdict";

export const size = { width: 1200, height: 630 };
export const contentType = "image/png";
export const alt = "댓글창에서 맞붙은 두 의견";

/** 메신저에 주소를 붙이면 두 의견이 맞붙은 그림이 뜬다. */
export default async function Image({ params }: { params: Promise<{ ref: string }> }) {
  const data = await fromApi<Analysis>(`/analyses/${encodeURIComponent((await params).ref)}`);
  const board = buildBoard(data?.claims ?? [], data?.relations ?? []);
  const text = new Map(data?.claims.map((c) => [c.id, c.text]));
  // 그림에서 읽히려면 짧아야 한다. 두 문장의 합이 가장 짧은 충돌을 쓴다.
  const pair = board.links
    .map((l) => [text.get(l.left)!, text.get(l.right)!])
    .sort((a, b) => a.join("").length - b.join("").length)[0];
  const font = await readFile(join(process.cwd(), "assets/BlackHanSans-Regular.ttf"));
  const sign = (bg: string, color: string, line: string) => (
    <div style={{ display: "flex", width: 600, height: 500, padding: 48, alignItems: "center", background: bg, color, fontSize: line.length > 40 ? 40 : 58, lineHeight: 1.18, wordBreak: "keep-all" }}>
      {line}
    </div>
  );
  return new ImageResponse(
    (
      <div style={{ display: "flex", flexDirection: "column", width: "100%", height: "100%", fontFamily: "voice", background: "#fff", color: "#1d1f1e" }}>
        <div style={{ display: "flex" }}>
          {sign("#ffc91f", "#1d1f1e", pair?.[0] ?? data?.topic ?? "CommentMap")}
          {sign("#0b6b4f", "#ffffff", pair?.[1] ?? (data ? verdict(data.stances) : "유튜브 댓글 분석"))}
        </div>
        <div style={{ display: "flex", flex: 1, alignItems: "center", justifyContent: "space-between", padding: "0 48px", fontSize: 36 }}>
          <span>{data?.topic}</span>
          <span>CommentMap</span>
        </div>
      </div>
    ),
    { ...size, fonts: [{ name: "voice", data: font, weight: 400 }] },
  );
}
