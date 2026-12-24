"""사람이 붙인 입장 라벨과 모델 판정을 비교한다.

1) python -m evals.stance sample   라벨 시트 만들기 (모델 판정은 일부러 숨긴다)
2) evals/stance_labels.csv 의 label 열에 positive / negative / neutral 입력
3) python -m evals.stance score    정확도, macro-F1, Cohen's kappa
"""

import argparse
import csv
import json
import random
import sys
from collections import Counter

from evals.structure import ROOT

SHEET = ROOT / "evals" / "stance_labels.csv"
LABELS = ("positive", "negative", "neutral")


def predictions() -> dict[tuple[str, str], tuple[str, str, str]]:
    out = {}
    for f in sorted((ROOT / "seed/opinionmaps").glob("*.json")):
        data = json.loads(f.read_text(encoding="utf-8"))
        for c in data["claims"]:
            out[f.stem, c["id"]] = (data["topic"], c["text"], c["stance"])
    return out


def score(pairs: list[tuple[str, str]]) -> dict[str, float]:
    """pairs: (사람, 모델)"""
    total = len(pairs)
    human, model = Counter(h for h, _ in pairs), Counter(m for _, m in pairs)
    hits = Counter(h for h, m in pairs if h == m)
    accuracy = sum(hits.values()) / total
    present = [x for x in LABELS if human[x] or model[x]]
    macro_f1 = sum(2 * hits[x] / (human[x] + model[x]) for x in present) / len(present)
    chance = sum(human[x] * model[x] for x in LABELS) / total**2
    kappa = 1.0 if chance == 1 else (accuracy - chance) / (1 - chance)
    return {"n": total, "accuracy": round(accuracy, 3), "macro_f1": round(macro_f1, 3), "kappa": round(kappa, 3)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["sample", "score"])
    command = parser.parse_args().command
    preds = predictions()
    if command == "sample":
        if SHEET.exists():
            sys.exit(f"{SHEET.name} 이 이미 있어요. 라벨을 지키려고 덮어쓰지 않았습니다.")
        rng = random.Random(20261225)
        # 다수 입장에 쏠리지 않도록 모델 판정별로 같은 수를 뽑고 순서를 섞는다.
        keys = [k for s in LABELS for k in rng.sample(sorted(k for k, v in preds.items() if v[2] == s), 30)]
        rng.shuffle(keys)
        with SHEET.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["slug", "claim_id", "topic", "claim", "label"])
            w.writerows([slug, cid, preds[slug, cid][0], preds[slug, cid][1], ""] for slug, cid in keys)
        print(f"{len(keys)}개 문항을 {SHEET.name} 에 저장했어요.")
        return
    with SHEET.open(encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f) if r["label"].strip()]
    if not rows:
        sys.exit("아직 라벨이 없어요. label 열을 채운 뒤 다시 실행하세요.")
    if bad := {r["label"] for r in rows} - set(LABELS):
        sys.exit(f"알 수 없는 라벨: {bad}")
    print(json.dumps(score([(r["label"], preds[r["slug"], r["claim_id"]][2]) for r in rows]), indent=2))


if __name__ == "__main__":
    main()
