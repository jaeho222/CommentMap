import json

from evals import structure
from evals.stance import score


def test_quality_has_not_regressed():
    baseline = json.loads(structure.BASELINE.read_text(encoding="utf-8"))
    assert structure.regressions(structure.measure(structure.load()), baseline) == []


def test_gate_catches_worse_results():
    base = {"grounded_rate": 1.0, "singleton_rate": 0.5, "near_duplicate_rate": 0.0, "stance_conflict_rate": 0.0}
    assert structure.regressions({**base, "grounded_rate": 0.9, "singleton_rate": 0.6}, base) == [
        "grounded_rate",
        "singleton_rate",
    ]


def test_stance_score():
    pairs = [("positive", "positive"), ("negative", "negative"), ("neutral", "negative"), ("neutral", "neutral")]
    result = score(pairs)
    assert result["accuracy"] == 0.75 and 0.6 < result["kappa"] < 0.65
