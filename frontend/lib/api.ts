import type { components } from "./schema";

type S = components["schemas"];
export type Analysis = S["AnalysisDetail"];
export type Summary = S["AnalysisSummary"];
export type Status = S["AnalysisStatus"];
export type Claim = S["ClaimOut"];
export type Relation = S["RelationOut"];
export type Clash = S["Clash"];
export type Ops = S["OpsSummary"];
export type Stance = Claim["stance"];

export const STANCE_LABEL: Record<Stance, string> = {
  negative: "부정",
  neutral: "중립",
  positive: "긍정",
};

/** 서버 컴포넌트 전용. 브라우저는 app/api 프록시를 거친다. */
export async function fromApi<T>(path: string): Promise<T | null> {
  const base = process.env.API_URL ?? "http://localhost:8000";
  const res = await fetch(`${base}/api${path}`, { cache: "no-store" });
  if (res.status === 404) return null;
  if (!res.ok) throw new Error(`API ${path} ${res.status}`);
  return res.json() as Promise<T>;
}
