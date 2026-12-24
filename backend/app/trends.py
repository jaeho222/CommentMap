"""구글 트렌드의 급상승 검색어에서 댓글이 활발한 유튜브 영상을 찾아 분석 대기열에 넣는다."""

import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import structlog
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import showcase
from app.config import Settings
from app.db import SessionLocal
from app.models import Analysis, TrendRun

log = structlog.get_logger()
FEED = "https://trends.google.com/trending/rss?geo=KR"
_TRAFFIC = "{https://trends.google.com/trending/rss}approx_traffic"


@dataclass(frozen=True)
class Trend:
    keyword: str
    volume: int


def parse_volume(label: str) -> int:
    m = re.fullmatch(r"([\d,.]+)\s*([KM]?)\+?", label.strip(), re.IGNORECASE)
    if not m:
        return 0
    return int(float(m[1].replace(",", "")) * {"": 1, "K": 1_000, "M": 1_000_000}[m[2].upper()])


def parse_feed(xml: bytes) -> list[Trend]:
    items = [
        Trend((i.findtext("title") or "").strip(), parse_volume(i.findtext(_TRAFFIC) or ""))
        for i in ET.fromstring(xml).iter("item")
    ]
    return sorted((t for t in items if t.keyword), key=lambda t: -t.volume)


def fetch_trends() -> list[Trend]:
    request = urllib.request.Request(FEED, headers={"User-Agent": "CommentMap/2.0"})
    with urllib.request.urlopen(request, timeout=20) as r:
        return parse_feed(r.read(2_000_000))


def find_video(keyword: str, min_comments: int) -> str | None:
    """최근 사흘 안에 올라온 관련 영상 중 댓글이 충분히 달린 첫 번째 영상."""
    from googleapiclient.discovery import build

    youtube = build("youtube", "v3", developerKey=os.environ["YOUTUBE_API_KEY"], cache_discovery=False)
    since = (datetime.now(UTC) - timedelta(days=3)).strftime("%Y-%m-%dT%H:%M:%SZ")
    found = (
        youtube.search()
        .list(part="id", q=keyword, type="video", order="relevance", publishedAfter=since, regionCode="KR",
              relevanceLanguage="ko", maxResults=15)
        .execute()
    )  # fmt: skip
    ids = [i["id"]["videoId"] for i in found.get("items", [])]
    if not ids:
        return None
    stats = youtube.videos().list(part="statistics", id=",".join(ids)).execute()
    enough = {v["id"] for v in stats["items"] if int(v["statistics"].get("commentCount", 0)) >= min_comments}
    return next((i for i in ids if i in enough), None)


def _start_run(session: Session, every_hours: int) -> int | None:
    """워커가 여러 대여도 정해진 시간에 한 번만 돈다."""
    showcase.lock(session)
    recent = select(TrendRun.id).where(TrendRun.started_at > func.now() - timedelta(hours=every_hours)).limit(1)
    if session.scalar(recent):
        session.rollback()
        return None
    run = TrendRun()
    session.add(run)
    session.commit()
    return run.id


def refresh(settings: Settings, trends=fetch_trends, video=find_video, session_factory=SessionLocal) -> int:
    """대기열에 넣은 분석 수. 아직 돌 시간이 아니거나 API 키가 없으면 0."""
    if not (os.getenv("YOUTUBE_API_KEY") and os.getenv("ANTHROPIC_API_KEY")):
        return 0
    with session_factory() as s:
        run_id = _start_run(s, settings.trend_every_hours)
    if run_id is None:
        return 0

    queued, error = 0, None
    try:
        with session_factory() as s:
            showcase.purge(s, settings.retention_days)
            fresh = Analysis.created_at > func.now() - timedelta(days=3)
            known = set(s.scalars(select(Analysis.trend_keyword).where(Analysis.trend_keyword.is_not(None), fresh)))
        # 유튜브 검색은 할당량을 많이 써서 후보를 넉넉히 뽑되 끝없이 찾지는 않는다.
        for trend in [t for t in trends() if t.keyword not in known][: settings.trend_picks * 3]:
            if queued >= settings.trend_picks:
                break
            video_id = video(trend.keyword, settings.trend_min_comments)
            if video_id is None:
                continue
            with session_factory() as s:
                s.add(
                    Analysis(
                        video_id=video_id,
                        topic=trend.keyword,
                        trend_keyword=trend.keyword,
                        search_volume=trend.volume,
                        max_comments=settings.trend_max_comments,
                        origin="trend",
                    )
                )
                try:
                    s.commit()
                    queued += 1
                except IntegrityError:  # 같은 영상을 이미 분석하는 중
                    s.rollback()
    except Exception as e:  # 화제를 못 찾아도 사용자가 요청한 분석은 계속해야 한다
        error = type(e).__name__
        log.exception("trend_refresh_failed")
    with session_factory() as s:
        run = s.get(TrendRun, run_id)
        run.queued, run.error = queued, error
        s.commit()
    log.info("trend_refresh", queued=queued, error=error)
    return queued
