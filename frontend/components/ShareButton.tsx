"use client";

import { useState } from "react";

export default function ShareButton({ title }: { title: string }) {
  const [state, setState] = useState<"idle" | "copied" | "failed">("idle");
  async function share() {
    const url = location.href.split("#")[0];
    // 휴대폰은 공유 창을, PC는 주소 복사를 쓴다.
    if (navigator.share && matchMedia("(pointer: coarse)").matches) {
      await navigator.share({ title, url }).catch(() => {});
      return;
    }
    try {
      await navigator.clipboard.writeText(url);
      setState("copied");
    } catch {
      setState("failed");
    }
    setTimeout(() => setState("idle"), 2000);
  }
  return (
    <button onClick={share} aria-live="polite" className="h-10 min-w-28 rounded-md border border-ink px-4 font-semibold hover:bg-panel">
      {{ idle: "공유하기", copied: "주소 복사됨", failed: "복사하지 못했어요" }[state]}
    </button>
  );
}
