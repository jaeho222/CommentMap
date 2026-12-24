import "@fontsource/black-han-sans/400.css";
import "@fontsource/ibm-plex-sans-kr/400.css";
import "@fontsource/ibm-plex-sans-kr/600.css";
import "@fontsource/ibm-plex-sans-kr/700.css";
import type { Metadata } from "next";
import { cookies } from "next/headers";
import Link from "next/link";
import AnalyzeForm from "@/components/AnalyzeForm";
import RememberPalette from "@/components/RememberPalette";
import { PALETTE_COOKIE, paletteVars, pickPalette } from "@/lib/palette";
import "./globals.css";

export const metadata: Metadata = {
  metadataBase: new URL(process.env.SITE_URL ?? "http://localhost:3000"),
  title: { default: "CommentMap", template: "%s | CommentMap" },
  description: "유튜브 댓글에서 어떤 의견이 서로 맞부딪치는지 보여줍니다.",
};

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  const palette = pickPalette((await cookies()).get(PALETTE_COOKIE)?.value);
  return (
    <html lang="ko" data-palette={palette.id} style={paletteVars(palette) as React.CSSProperties}>
      <body>
        <RememberPalette id={palette.id} />
        <header className="border-b border-line bg-paper md:sticky md:top-0 md:z-20">
          <div className="mx-auto flex max-w-[1180px] flex-wrap items-center gap-x-6 gap-y-2 px-4 py-2.5 md:flex-nowrap">
            <Link href="/" className="font-voice text-[22px] leading-none">
              CommentMap
            </Link>
            <AnalyzeForm />
            <Link href="/#mine" className="ml-auto text-sm font-semibold hover:underline md:whitespace-nowrap">
              내 분석
            </Link>
          </div>
        </header>
        {children}
        <footer className="border-t border-line">
          <div className="mx-auto flex max-w-[1180px] flex-wrap gap-x-5 gap-y-1 px-4 py-6 text-[13px] text-mute">
            <span>댓글은 유튜브 공개 댓글이고, 의견 정리와 긍정·부정 구분은 AI가 했어요. 틀릴 수 있어요.</span>
            <Link href="/ops" className="underline underline-offset-2 md:ml-auto">
              운영 현황
            </Link>
          </div>
        </footer>
      </body>
    </html>
  );
}
