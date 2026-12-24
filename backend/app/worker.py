"""분석 워커. 실행: python -m app.worker"""

import os
import signal
import time

import structlog
from sqlalchemy import func

from app import headline, queue, repository, showcase, trends
from app.config import Settings, get_settings
from app.db import SessionLocal
from app.models import Analysis, LlmCall

log = structlog.get_logger()


class UserFacingError(Exception):
    """다시 시도해도 같은 결과라서, 사용자에게 이유를 그대로 보여줄 오류."""


def run_pipeline(job: Analysis) -> tuple[str, str, list[dict], dict]:
    """(영상 제목, 주제, 댓글, OpinionMap). 무거운 의존성은 워커에서만 불러온다."""
    if not (os.getenv("ANTHROPIC_API_KEY") and os.getenv("YOUTUBE_API_KEY")):
        raise UserFacingError("서버에 API 키가 없어 새 영상은 분석할 수 없어요. 예시 분석은 볼 수 있어요.")
    from analyzer import analyze
    from collector import collect
    from collector.youtube import get_video_title

    title = get_video_title(job.video_id)
    comments = collect(job.video_id, max_comments=job.max_comments)
    if not comments:
        raise UserFacingError("분석할 댓글이 없어요. 댓글이 열려 있는 영상인지 확인해 주세요.")
    topic = job.topic or title
    return title, topic, comments, analyze(comments=comments, topic=topic, use_api=True)


def process(job: Analysis, settings: Settings, pipeline=run_pipeline, session_factory=SessionLocal) -> None:
    from analyzer import claude_client

    attempt = job.attempts
    bound = log.bind(analysis_id=str(job.id), attempt=attempt)

    def before_call(stage: str) -> None:
        with session_factory() as s:
            if repository.spent_today(s) >= settings.daily_budget_usd:
                raise UserFacingError("오늘 쓸 수 있는 분석 예산을 다 썼어요. 내일 다시 요청해 주세요.")
            queue.heartbeat(s, job.id, attempt, stage, settings.lease_seconds)

    def after_call(call: dict) -> None:
        with session_factory() as s:
            s.add(LlmCall(analysis_id=job.id, **call))
            s.commit()
        bound.info("llm_call", **call)

    try:
        with claude_client.observe(before_call, after_call):
            title, topic, comments, result = pipeline(job)
            # 두 문장은 예시 목록에만 쓰인다. 사용자가 요청한 분석에는 비용을 들이지 않는다.
            publishable, name, lines = False, "", None
            if job.origin == "trend":
                publishable, name, lines = headline.write(topic, repository.grounded(comments, result["claims"]))
        with session_factory() as s:
            row = queue.lock_owned(s, job.id, attempt)
            repository.save_result(s, row, comments, result)
            row.video_title, row.topic, row.headline = title, name or topic, lines
            row.status, row.stage, row.finished_at, row.lease_until = "done", "done", func.now(), None
            if publishable:
                s.flush()
                s.refresh(row)
                bound.info("showcase", listed=showcase.promote(s, row, settings.showcase_slots))
            s.commit()
        bound.info("done")
    except queue.LostLease:
        bound.warning("lost_lease")
    except Exception as error:
        # 모델이 형식을 어긴 응답(ValueError)이나 네트워크 오류는 다시 시도할 가치가 있다.
        retry = not isinstance(error, UserFacingError)
        message = "분석 중 문제가 생겼어요. 잠시 후 다시 요청해 주세요." if retry else str(error)
        bound.exception("failed", retry=retry)
        try:
            with session_factory() as s:
                queue.fail(s, job.id, attempt, message, retry=retry, max_attempts=settings.max_attempts)
        except queue.LostLease:
            bound.warning("lost_lease")


def main() -> None:
    settings = get_settings()
    stopping = False

    def stop(*_):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    log.info("worker_started")
    while not stopping:
        with SessionLocal() as s:
            job = queue.claim_next(s, lease_seconds=settings.lease_seconds, max_attempts=settings.max_attempts)
        if job:
            process(job, settings)
        elif not trends.refresh(settings):
            time.sleep(settings.poll_seconds)


if __name__ == "__main__":
    main()
