from app.masking import mask
from app.models import Analysis, Claim, LlmCall, Relation

URL = "https://youtu.be/{}"


def post(client, video="abcdefghijk", **kw):
    return client.post("/api/analyses", json={"url": URL.format(video), **kw})


def test_create_returns_202_and_reuses_in_flight_job(client):
    first, second = post(client), post(client)
    assert first.status_code == 202
    assert first.json()["status"] == "queued"
    assert first.json()["id"] == second.json()["id"]
    assert second.json()["reused"] is True
    assert client.get(first.headers["location"]).json()["stage"] == "queued"


def test_rejects_non_youtube_url(client):
    r = client.post("/api/analyses", json={"url": "https://youtube.com.evil.example/watch?v=abcdefghijk"})
    assert r.status_code == 422


def test_hourly_limit_per_client(client):
    assert post(client, "a" * 11).status_code == 202
    assert post(client, "b" * 11).status_code == 202
    assert post(client, "c" * 11).status_code == 429
    other = client.post("/api/analyses", json={"url": URL.format("c" * 11)}, headers={"x-client-ip": "9.9.9.9"})
    assert other.status_code == 202


def test_daily_budget_stops_new_work(client, session):
    session.add(LlmCall(stage="extract", model="m", cost_usd=1.0))
    session.commit()
    assert post(client).status_code == 503


def test_user_analysis_is_not_listed(client):
    post(client)
    assert client.get("/api/analyses").json() == []


def test_unknown_analysis_is_404(client):
    assert client.get("/api/analyses/nope").status_code == 404


def test_ops_reports_usage_per_stage(client, session):
    session.add_all(
        LlmCall(stage="extract", model="m", input_tokens=10, latency_ms=ms, cost_usd=0.01, error=err)
        for ms, err in [(100, None), (300, "Timeout")]
    )
    session.commit()
    stage = client.get("/api/ops").json()["stages"][0]
    assert (stage["calls"], stage["failures"], stage["input_tokens"], stage["p50_ms"]) == (2, 1, 20, 200)


def test_slurs_are_masked_only_on_the_way_out():
    assert mask("짱깨 폰") == "○○ 폰"
    assert mask("홍어 맛집") == "홍어 맛집"


def test_clash_prefers_opinions_liked_on_both_sides(client, session):
    a = Analysis(slug="demo", video_id="a" * 11, topic="가격", status="done")
    session.add(a)
    session.flush()
    for key, stance, likes in [
        ("n1", "negative", 90),
        ("n2", "negative", 10),
        ("p1", "positive", 0),
        ("p2", "positive", 8),
    ]:
        text = f"{key} 의견을 적은 문장"
        session.add(
            Claim(analysis_id=a.id, key=key, text=text, stance=stance, comment_count=1, likes=likes, evidence=[])
        )
    session.add(Relation(analysis_id=a.id, source="n1", target="p1", type="attack"))
    session.add(Relation(analysis_id=a.id, source="p2", target="n2", type="attack"))
    session.commit()
    [clash] = client.get("/api/clashes").json()
    assert (clash["negative"]["likes"], clash["positive"]["likes"]) == (10, 8)
