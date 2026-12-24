"""PostgreSQL을 작업 큐로 쓴다. 왜 Redis가 아닌지는 docs/decisions.md 2번 참고.

- SKIP LOCKED: 워커가 여러 대여도 같은 작업을 동시에 집지 않는다.
- lease: 워커가 죽으면 lease가 끝난 뒤 다른 워커가 이어받는다.
- attempts를 펜싱 토큰으로 쓴다: 늦게 살아난 옛 워커는 결과를 덮어쓸 수 없다.
"""

import uuid
from datetime import timedelta

from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Analysis


class LostLease(Exception):
    """작업의 소유권이 다른 워커로 넘어갔다."""


def enqueue(
    session: Session, *, video_id: str, topic: str, max_comments: int, client_hash: str, reuse_hours: int
) -> tuple[Analysis, bool]:
    """(분석, 재사용 여부). 같은 요청이 진행 중이거나 최근에 끝났으면 그대로 돌려준다."""
    same = (Analysis.video_id == video_id, Analysis.topic == topic, Analysis.max_comments == max_comments)
    reusable = (
        select(Analysis)
        .where(
            *same,
            or_(
                Analysis.status.in_(("queued", "running")),
                and_(
                    Analysis.status == "done",
                    Analysis.finished_at > func.now() - timedelta(hours=reuse_hours),
                ),
            ),
        )
        .order_by(Analysis.created_at.desc())
        .limit(1)
    )
    if found := session.scalar(reusable):
        return found, True

    analysis = Analysis(video_id=video_id, topic=topic, max_comments=max_comments, client_hash=client_hash)
    session.add(analysis)
    try:
        session.commit()
    except IntegrityError:  # 동시에 들어온 같은 요청이 먼저 저장됨
        session.rollback()
        return session.scalars(reusable).one(), True
    return analysis, False


def claim_next(session: Session, *, lease_seconds: int, max_attempts: int) -> Analysis | None:
    expired = and_(Analysis.status == "running", Analysis.lease_until < func.now())
    session.execute(
        update(Analysis)
        .where(expired, Analysis.attempts >= max_attempts)
        .values(status="failed", error="분석이 여러 번 중단됐어요. 잠시 후 다시 요청해 주세요.", finished_at=func.now())
    )
    job = session.scalar(
        select(Analysis)
        .where(or_(and_(Analysis.status == "queued", Analysis.run_after <= func.now()), expired))
        .order_by(Analysis.created_at)
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    if job:
        job.status = "running"
        job.stage = "collect"
        job.attempts += 1
        job.lease_until = func.now() + timedelta(seconds=lease_seconds)
    session.commit()
    if job:
        session.refresh(job)
    return job


def _owned(analysis_id: uuid.UUID, attempt: int):
    return and_(Analysis.id == analysis_id, Analysis.status == "running", Analysis.attempts == attempt)


def heartbeat(session: Session, analysis_id: uuid.UUID, attempt: int, stage: str, lease_seconds: int) -> None:
    result = session.execute(
        update(Analysis)
        .where(_owned(analysis_id, attempt))
        .values(stage=stage, lease_until=func.now() + timedelta(seconds=lease_seconds))
    )
    session.commit()
    if result.rowcount == 0:
        raise LostLease


def lock_owned(session: Session, analysis_id: uuid.UUID, attempt: int) -> Analysis:
    """결과를 쓰기 직전에 소유권을 잠그고 확인한다. 커밋은 호출한 쪽이 한다."""
    job = session.scalar(select(Analysis).where(_owned(analysis_id, attempt)).with_for_update())
    if job is None:
        raise LostLease
    return job


def fail(session: Session, analysis_id: uuid.UUID, attempt: int, message: str, *, retry: bool, max_attempts: int):
    job = lock_owned(session, analysis_id, attempt)
    job.lease_until = None
    if retry and attempt < max_attempts:
        job.status, job.stage = "queued", "queued"
        job.run_after = func.now() + timedelta(seconds=10 * 2**attempt)
    else:
        job.status, job.error, job.finished_at = "failed", message, func.now()
    session.commit()
