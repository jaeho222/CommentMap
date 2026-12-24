"""가짜 LLM과 임베딩으로 분석 파이프라인 전체를 돌린다."""

import numpy as np
import pytest

import analyzer.claim_extractor as extractor
import analyzer.claim_matcher as matcher
import analyzer.claim_merger as merger
import analyzer.relation_matcher as relater
import analyzer.stance_classifier as stancer
from analyzer import analyze

COMMENTS = [
    {"id": "1", "text": "가격이 너무 비싸요", "likes": 3, "time": "2026-01-01T00:00:00Z"},
    {"id": "2", "text": "가격이 정말 비싸네요", "likes": 1, "time": "2026-01-01T00:00:00Z"},
    {"id": "3", "text": "이 정도면 살 만합니다", "likes": 9, "time": "2026-01-01T00:00:00Z"},
]


def test_extraction_rejects_broken_json(monkeypatch, tmp_path):
    monkeypatch.setattr("analyzer.cache.CACHE_DIR", tmp_path)
    monkeypatch.setattr(extractor, "ask_claude", lambda **_: '{"results": [')
    with pytest.raises(ValueError):
        extractor.extract_claims_with_claude(COMMENTS)
    assert not list(tmp_path.rglob("*.json"))  # 실패한 응답은 캐시에 남지 않는다


def test_analyze_refuses_to_spend_without_flag():
    with pytest.raises(RuntimeError):
        analyze(COMMENTS, topic="가격", use_api=False)


def test_same_opinions_are_merged(monkeypatch):
    results = [{"comment_id": c["id"], "claims": [{"text": c["text"]}]} for c in COMMENTS]
    vectors = np.array([[1, 0], [0.99, 0.14], [0, 1]], dtype=float)
    monkeypatch.setattr(merger, "embed_comments", lambda claims: vectors[: len(claims)])
    monkeypatch.setattr(
        merger,
        "match_claim_pairs",
        lambda pairs: [
            {"pair_id": i, "decision": "same" if "비싸" in p["claim_a"] and "비싸" in p["claim_b"] else "different"}
            for i, p in enumerate(pairs)
        ],
    )
    groups = merger.merge_claims(results)
    assert sorted(len(set(g["comment_ids"])) for g in groups) == [1, 2]


def test_every_llm_stage_has_a_name():
    source = "".join(open(m.__file__, encoding="utf-8").read() for m in (extractor, matcher, relater, stancer))
    assert all(f'stage="{s}"' in source for s in ("extract", "merge", "stance", "relate"))
