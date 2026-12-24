from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app import headline, showcase, trends, worker
from app.db import SessionLocal
from app.interest import interest
from app.models import Analysis, Claim, TrendRun

FEED = """<rss xmlns:ht="https://trends.google.com/trending/rss"><channel>
<item><title>작은 화제</title><ht:approx_traffic>200+</ht:approx_traffic></item>
<item><title>큰 화제</title><ht:approx_traffic>50K+</ht:approx_traffic></item>
</channel></rss>""".encode()


def make(session, *, days=0.0, volume=0, claims=12, listed=False, origin="trend", keyword=None):
    a = Analysis(
        video_id="v" * 11,
        status="done",
        origin=origin,
        listed=listed,
        search_volume=volume,
        trend_keyword=keyword,
        finished_at=datetime.now(UTC) - timedelta(days=days),
    )
    session.add(a)
    session.flush()
    session.add_all(
        Claim(analysis_id=a.id, key=f"c{i}", text="t", stance=("negative", "positive")[i % 2], comment_count=1)
        for i in range(claims)
    )
    session.commit()
    return a


def test_interest_rewards_new_searched_visited_and_contested():
    base = {"search_volume": 2000, "visits": 10, "negative": 10, "positive": 10, "age_days": 1}
    score = interest(**base)
    assert 0 < score < 100
    assert interest(**{**base, "age_days": 4}) == pytest.approx(score / 2, abs=0.1)
    for better in ({"search_volume": 50_000}, {"visits": 500}):
        assert interest(**{**base, **better}) > score
    assert interest(**{**base, "positive": 1}) < score


def test_new_topic_replaces_the_least_interesting_one(session):
    old = make(session, days=20, volume=50_000, listed=True)
    hot = make(session, days=1, volume=50_000, listed=True)
    new = make(session, volume=2_000)
    assert showcase.promote(session, new, slots=2)
    session.commit()
    assert (old.listed, hot.listed, new.listed) == (False, True, True)


def test_weak_topic_does_not_push_out_a_better_one(session):
    make(session, volume=50_000, listed=True)
    assert not showcase.promote(session, make(session, days=5), slots=1)
    assert not showcase.promote(session, make(session, volume=99_999, claims=3), slots=5)


def test_same_keyword_is_updated_in_place(session):
    before = make(session, volume=50_000, listed=True, keyword="아이폰")
    other = make(session, days=9, listed=True)
    after = make(session, keyword="아이폰")
    assert showcase.promote(session, after, slots=2)
    assert (before.listed, other.listed, after.listed) == (False, True, True)


def test_purge_removes_expired_data_but_keeps_shown_samples(session):
    make(session, days=31, listed=True)
    make(session, days=31, origin="seed")
    sample = make(session, days=90, origin="seed", listed=True)
    recent = make(session, days=29)
    assert showcase.purge(session, 30) == 2
    assert set(session.scalars(select(Analysis.id))) == {sample.id, recent.id}


def test_feed_is_sorted_by_search_volume():
    assert trends.parse_feed(FEED) == [trends.Trend("큰 화제", 50_000), trends.Trend("작은 화제", 200)]
    assert trends.parse_volume("이상한 값") == 0


@pytest.fixture
def keys(monkeypatch):
    monkeypatch.setenv("YOUTUBE_API_KEY", "x")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")


def found(keyword, _):
    return {"큰 화제": "b" * 11, "작은 화제": "s" * 11}.get(keyword)


def test_refresh_queues_once_per_interval(session, settings, keys):
    def feed():
        return trends.parse_feed(FEED)

    assert trends.refresh(settings, feed, found) == 2
    assert trends.refresh(settings, feed, found) == 0
    assert {a.trend_keyword for a in session.scalars(select(Analysis))} == {"큰 화제", "작은 화제"}


def test_refresh_failure_is_recorded_not_raised(session, settings, keys):
    def broken():
        raise TimeoutError

    assert trends.refresh(settings, broken, found) == 0
    assert session.scalar(select(TrendRun.error)) == "TimeoutError"


def test_refresh_does_nothing_without_keys(session, settings, monkeypatch):
    monkeypatch.delenv("YOUTUBE_API_KEY", raising=False)
    assert trends.refresh(settings, lambda: 1 / 0, found) == 0
    assert session.scalar(select(TrendRun.id)) is None


CLAIMS = [
    {"id": "c1", "text": "비싸다", "stance": "negative", "count": 1},
    {"id": "c2", "text": "싸다", "stance": "positive", "count": 1},
]


def reply(neg_claims='["c1"]', text="비싸다", publishable="true"):
    return (
        f'{{"publishable": {publishable}, "topic": "가격", "negative": {{"text": "{text}", "claims": {neg_claims}}},'
        f' "positive": {{"text": "싸다", "claims": ["c2"]}}}}'
    )


def test_headline_must_cite_real_claims_on_the_right_side():
    ok, topic, lines = headline.parse(reply(), CLAIMS)
    assert ok and topic == "가격" and lines["negative"] == {"text": "비싸다", "claims": ["c1"]}
    for bad in (reply('["c2"]'), reply('["c9"]'), reply('["c1", "c9"]'), reply("[]"), reply(text="가" * 27)):
        assert headline.parse(bad, CLAIMS)[2] is None


def test_sensitive_or_broken_headline_is_not_published():
    for bad in (reply(publishable="false"), reply(publishable='"yes"'), "죄송합니다", "{oops}"):
        assert headline.parse(bad, CLAIMS) == (False, "", None)


@pytest.mark.parametrize("publishable", [True, False])
def test_finished_trend_goes_to_the_front_page_only_if_publishable(session, settings, monkeypatch, publishable):
    from app import queue

    session.add(Analysis(video_id="t" * 11, topic="검색어", trend_keyword="검색어", origin="trend", search_volume=2000))
    session.commit()
    with SessionLocal() as s:
        job = queue.claim_next(s, lease_seconds=60, max_attempts=3)
    comments = [{"id": str(i), "text": f"댓글 {i}", "likes": 0} for i in range(12)]
    claims = [
        {"id": f"c{i}", "text": f"의견 {i}", "count": 1, "stance": "negative", "sample_comments": [f"댓글 {i}"]}
        for i in range(12)
    ]
    monkeypatch.setattr(headline, "write", lambda *_: (publishable, "새 이름", None))
    worker.process(job, settings, lambda _: ("제목", "검색어", comments, {"claims": claims, "relations": []}))
    row = session.get(Analysis, job.id)
    assert (row.status, row.topic, row.listed) == ("done", "새 이름", publishable)
