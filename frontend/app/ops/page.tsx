import type { Metadata } from "next";
import { connection } from "next/server";
import { fromApi, type Ops } from "@/lib/api";

export const metadata: Metadata = { title: "운영 현황" };

const STAGE: Record<string, string> = { extract: "의견 뽑기", merge: "의견 합치기", stance: "입장 나누기", relate: "관계 잇기" };
const usd = (n: number) => `$${n.toFixed(4)}`;
const num = (n: number) => n.toLocaleString("ko-KR");

export default async function OpsPage() {
  await connection();
  const ops = (await fromApi<Ops>("/ops"))!;
  const waiting = (ops.queue.queued ?? 0) + (ops.queue.running ?? 0);
  return (
    <main className="mx-auto max-w-6xl px-5 pb-24">
      <h1 className="mt-6 text-4xl font-extrabold tracking-tight">운영 현황</h1>
      <p className="mt-6 text-lg">
        오늘 AI 호출에 <b>{usd(ops.spent_today_usd)}</b>를 썼어요. {usd(ops.daily_budget_usd)}에 닿으면 새 분석을 멈춰요.
      </p>
      <progress value={ops.spent_today_usd} max={ops.daily_budget_usd} aria-label="오늘 예산 사용량" className="mt-3 h-4 w-full max-w-xl accent-ink" />
      <p className="mt-6">
        대기 또는 진행 중 {waiting}개, 완료 {ops.queue.done ?? 0}개, 실패 {ops.queue.failed ?? 0}개
      </p>
      <h2 className="mt-12 text-2xl font-extrabold">단계별 AI 호출</h2>
      {ops.stages.length === 0 ? (
        <p className="mt-3 bg-wash p-6">아직 호출 기록이 없어요. 영상을 분석하면 단계별 비용과 응답 시간이 여기에 쌓여요.</p>
      ) : (
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[42rem] text-right tabular-nums">
            <thead className="border-b-2 border-ink text-sm">
              <tr>
                {["단계", "호출", "실패", "입력 토큰", "출력 토큰", "중앙값", "95%", "비용"].map((h) => (
                  <th key={h} scope="col" className="py-2 first:text-left">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {ops.stages.map((s) => (
                <tr key={s.stage} className="border-b border-line">
                  <th scope="row" className="py-3 text-left">{STAGE[s.stage] ?? s.stage}</th>
                  <td>{num(s.calls)}</td>
                  <td className={s.failures ? "font-bold text-neg" : ""}>{num(s.failures)}</td>
                  <td>{num(s.input_tokens)}</td>
                  <td>{num(s.output_tokens)}</td>
                  <td>{num(s.p50_ms)}ms</td>
                  <td>{num(s.p95_ms)}ms</td>
                  <td>{usd(s.cost_usd)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </main>
  );
}
