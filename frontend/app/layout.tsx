import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "CommentMap", template: "%s | CommentMap" },
  description: "유튜브 댓글에서 어떤 의견이 서로 맞부딪치는지 보여줍니다.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ko">
      <body className="antialiased">
        <header className="mx-auto flex max-w-6xl items-baseline justify-between px-5 py-5">
          <Link href="/" className="text-lg font-extrabold tracking-tight">
            CommentMap
          </Link>
          <Link href="/ops" className="text-sm text-mute underline-offset-4 hover:underline">
            운영 현황
          </Link>
        </header>
        {children}
      </body>
    </html>
  );
}
