"""LLM을 다시 부르지 않고 결과 파일만으로 품질을 잰다. CI에서 기준선보다 나빠지면 실패한다.

실행: python -m evals.structure [--update]
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASELINE = Path(__file__).with_name("baseline.json")
NEAR_DUPLICATE = 0.6

# 값이 클수록 좋은 지표와 작을수록 좋은 지표
HIGHER = {"grounded_rate"}
LOWER = {"singleton_rate", "near_duplicate_rate", "stance_conflict_rate"}
TOLERANCE = 0.01


def trigrams(text: str) -> set[str]:
    s = "".join(text.split())
    return {s[i : i + 3] for i in range(max(1, len(s) - 2))}


def near_duplicates(texts: list[str]) -> int:
    """글자가 거의 같은데 합쳐지지 않은 주장이 하나라도 짝으로 있는 주장 수."""
    grams = [trigrams(t) for t in texts]
    hit = set()
    for i in range(len(grams)):
        for j in range(i + 1, len(grams)):
            if len(grams[i] & grams[j]) / len(grams[i] | grams[j]) >= NEAR_DUPLICATE:
                hit |= {i, j}
    return len(hit)


def measure(pairs: list[tuple[list[dict], dict]]) -> dict[str, float]:
    n = Counter()
    for comments, result in pairs:
        source = {c["text"].strip() for c in comments}
        stance = {c["id"]: c["stance"] for c in result["claims"]}
        n["claims"] += len(result["claims"])
        n["singletons"] += sum(c["count"] == 1 for c in result["claims"])
        n["duplicates"] += near_duplicates([c["text"] for c in result["claims"]])
        for claim in result["claims"]:
            n["evidence"] += len(claim["sample_comments"])
            n["grounded"] += sum(t.strip() in source for t in claim["sample_comments"])
        for r in result["relations"]:
            if r["type"] == "support":
                n["supports"] += 1
                n["conflicts"] += {stance.get(r["from"]), stance.get(r["to"])} == {"positive", "negative"}

    def rate(a: str, b: str) -> float:
        return round(n[a] / n[b], 4) if n[b] else 0.0

    return {
        "claims": n["claims"],
        "grounded_rate": rate("grounded", "evidence"),
        "singleton_rate": rate("singletons", "claims"),
        "near_duplicate_rate": rate("duplicates", "claims"),
        "stance_conflict_rate": rate("conflicts", "supports"),
    }


def regressions(current: dict, baseline: dict) -> list[str]:
    bad = [k for k in HIGHER if current[k] < baseline[k] - TOLERANCE]
    bad += [k for k in LOWER if current[k] > baseline[k] + TOLERANCE]
    return sorted(bad)


def load() -> list[tuple[list[dict], dict]]:
    return [
        (json.loads((ROOT / "seed/comments" / f.name).read_text(encoding="utf-8")), json.loads(f.read_text("utf-8")))
        for f in sorted((ROOT / "seed/opinionmaps").glob("*.json"))
    ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--update", action="store_true", help="지금 값을 새 기준선으로 저장")
    args = parser.parse_args()
    current = measure(load())
    if args.update:
        BASELINE.write_text(json.dumps(current, indent=2) + "\n", encoding="utf-8")
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    for key, value in current.items():
        print(f"{key:22} {value:<8} 기준선 {baseline[key]}")
    if bad := regressions(current, baseline):
        sys.exit(f"품질 하락: {', '.join(bad)}")


if __name__ == "__main__":
    main()
