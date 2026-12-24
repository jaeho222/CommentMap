from types import SimpleNamespace

import pytest
from sqlalchemy import select

from analyzer import claude_client
from app import queue, repository, worker
from app.db import SessionLocal
from app.models import Analysis, Claim, LlmCall, Relation

COMMENTS = [
    {"id": "1", "text": "비싸다", "likes": 5, "time": "2026-01-01T00:00:00Z"},
    {"id": "2", "text": "살 만하다", "likes": 9, "time": "2026-01-01T00:00:00Z"},
]


def claim(key, text, sample, stance="negative", count=1):
    return {"id": key, "text": text, "count": count, "stance": stance, "sample_comments": sample}


RESULT = {
    "claims": [
        claim("c1", "가격이 비싸다", ["비싸다"]),
        claim("c2", "살 만하다", ["살 만하다"], "positive"),
        claim("c3", "지어낸 주장", ["원문에 없는 댓글"]),
    ],
    "relations": [{"from": "c1", "to": "c2", "type": "attack"}, {"from": "c3", "to": "c1", "type": "support"}],
}


class FakeClient:
    def __init__(self, stop="end_turn"):
        self.messages = self
        self.stop = stop

    def create(self, **_):
        return SimpleNamespace(
            usage=SimpleNamespace(input_tokens=1000, output_tokens=200),
            stop_reason=self.stop,
            content=[SimpleNamespace(type="text", text="{}")],
        )


@pytest.fixture
def job(session):
    queue.enqueue(session, video_id="a" * 11, topic="", max_comments=100, client_hash="c", reuse_hours=24)
    with SessionLocal() as s:
        return queue.claim_next(s, lease_seconds=60, max_attempts=3)


def test_saves_result_and_drops_ungrounded_claims(session, settings, job, monkeypatch):
    monkeypatch.setattr(claude_client, "get_client", FakeClient)

    def pipeline(_):
        claude_client.ask_claude("p", stage="extract")
        return "제목", "주제", COMMENTS, RESULT

    worker.process(job, settings, pipeline)
    assert session.get(Analysis, job.id).status == "done"
    assert set(session.scalars(select(Claim.key))) == {"c1", "c2"}
    assert [(r.source, r.target) for r in session.scalars(select(Relation))] == [("c1", "c2")]
    call = session.scalar(select(LlmCall))
    assert (call.stage, call.input_tokens, float(call.cost_usd)) == ("extract", 1000, 0.0002)


def test_truncated_response_is_recorded_and_retried(session, settings, job, monkeypatch):
    monkeypatch.setattr(claude_client, "get_client", lambda: FakeClient(stop="max_tokens"))
    worker.process(job, settings, lambda _: claude_client.ask_claude("p", stage="merge"))
    row = session.get(Analysis, job.id)
    assert row.status == "queued" and row.attempts == 1
    call = session.scalar(select(LlmCall))
    assert call.error == "TruncatedResponse" and call.cost_usd > 0


def test_budget_is_checked_before_every_call(session, settings, job, monkeypatch):
    monkeypatch.setattr(claude_client, "get_client", FakeClient)
    session.add(LlmCall(stage="extract", model="m", cost_usd=settings.daily_budget_usd))
    session.commit()
    worker.process(job, settings, lambda _: claude_client.ask_claude("p", stage="extract"))
    row = session.get(Analysis, job.id)
    assert row.status == "failed" and "예산" in row.error


def test_internal_errors_are_not_shown_to_users(session, settings, job):
    def boom(_):
        raise RuntimeError("secret internals")

    job.attempts = settings.max_attempts
    session.get(Analysis, job.id).attempts = settings.max_attempts
    session.commit()
    worker.process(job, settings, boom)
    session.expire_all()
    assert session.get(Analysis, job.id).status == "failed"
    assert "secret" not in session.get(Analysis, job.id).error


def test_buried_opinion_needs_repetition_and_low_likes(session, job):
    comments = [{"id": str(i), "text": f"t{i}", "likes": 0} for i in range(7)]
    comments += [{"id": f"p{i}", "text": f"p{i}", "likes": 50} for i in range(3)]
    result = {
        "claims": [
            claim("c1", "반복되지만 묻힘", ["t0", "t1", "t2"], count=3),
            claim("c2", "두 번뿐", ["t3", "t4"], count=2),
            claim("c3", "인기 있음", ["p0", "t5", "t6"], count=3),
        ],
        "relations": [],
    }
    repository.save_result(session, session.get(Analysis, job.id), comments, result)
    session.commit()
    assert list(session.scalars(select(Claim.key).where(Claim.buried))) == ["c1"]


def test_unknown_model_is_priced_conservatively():
    assert claude_client.cost_usd("new-model", 1_000_000, 0) >= max(p[0] for p in claude_client.PRICES.values())
