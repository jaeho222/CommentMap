"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import type { Status } from "@/lib/api";
import { addMine } from "@/lib/mine";

export default function AnalyzeForm() {
  const router = useRouter();
  const [url, setUrl] = useState("");
  const [topic, setTopic] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit() {
    setBusy(true);
    setError("");
    try {
      const res = await fetch("/api/analyses", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ url, topic }),
      });
      const body = await res.json();
      if (res.ok) {
        const { id } = body as Status;
        addMine({ id, label: topic.trim() || url.trim(), at: new Date().toISOString() });
        setUrl("");
        setTopic("");
        router.push(`/a/${id}`);
      } else {
        setError(typeof body.detail === "string" ? body.detail : "입력한 내용을 다시 확인해 주세요.");
      }
    } catch {
      setError("연결이 끊겼어요. 인터넷 연결을 확인하고 다시 시도해 주세요.");
    }
    setBusy(false);
  }

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        void submit();
      }}
      className="relative order-last w-full md:order-none md:max-w-2xl md:flex-1"
    >
      <div className="flex h-11 rounded-md border border-ink bg-paper focus-within:ring-2 focus-within:ring-ink">
        <input
          aria-label="유튜브 영상 주소"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          required
          maxLength={300}
          placeholder="유튜브 영상 주소 붙여넣기"
          className="min-w-0 flex-[3] bg-transparent px-3 outline-none placeholder:text-mute"
        />
        {url && (
          <input
            aria-label="주제 (선택)"
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            maxLength={100}
            placeholder="주제 (선택)"
            className="min-w-0 flex-[2] border-l border-line bg-transparent px-3 outline-none placeholder:text-mute"
          />
        )}
        <button disabled={busy} className="shrink-0 rounded-r-[5px] bg-ink px-4 font-semibold text-paper disabled:opacity-60">
          {busy ? "보내는 중" : "분석"}
        </button>
      </div>
      {error && (
        <p role="alert" className="mt-1 rounded-md bg-ink px-3 py-2 text-sm text-paper md:absolute md:inset-x-0 md:top-full">
          {error}
        </p>
      )}
    </form>
  );
}
