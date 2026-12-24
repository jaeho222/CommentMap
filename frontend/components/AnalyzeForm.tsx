"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import type { Status } from "@/lib/api";

export default function AnalyzeForm() {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(form: FormData) {
    setBusy(true);
    setError("");
    try {
      const res = await fetch("/api/analyses", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ url: form.get("url"), topic: form.get("topic") }),
      });
      const body = await res.json();
      if (res.ok) return router.push(`/a/${(body as Status).id}`);
      setError(typeof body.detail === "string" ? body.detail : "입력한 내용을 다시 확인해 주세요.");
    } catch {
      setError("연결이 끊겼어요. 인터넷 연결을 확인하고 다시 시도해 주세요.");
    }
    setBusy(false);
  }

  const field = "mt-1 block h-12 w-full border-2 border-ink bg-white px-3 text-base font-normal placeholder:text-mute";
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        void submit(new FormData(e.currentTarget));
      }}
      className="grid gap-3 sm:grid-cols-[1.5fr_1fr_auto] sm:items-end"
    >
      <label className="text-sm font-bold">
        유튜브 영상 주소
        <input name="url" required maxLength={300} placeholder="https://youtu.be/..." className={field} />
      </label>
      <label className="text-sm font-bold">
        주제 (비우면 영상 제목)
        <input name="topic" maxLength={100} placeholder="예: 아이폰 가격" className={field} />
      </label>
      <button disabled={busy} className="h-12 bg-ink px-6 font-bold text-white hover:bg-black disabled:opacity-60">
        {busy ? "요청 중" : "댓글 분석하기"}
      </button>
      {error && (
        <p role="alert" className="font-semibold text-neg sm:col-span-3">
          {error}
        </p>
      )}
    </form>
  );
}
