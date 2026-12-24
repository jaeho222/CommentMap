from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from sqlalchemy import func, select, update

from app import queue
from app.db import SessionLocal
from app.models import Analysis


def add(session, video="a" * 11, **kw):
    row, reused = queue.enqueue(
        session, video_id=video, topic="", max_comments=100, client_hash="c", reuse_hours=24, **kw
    )
    return row, reused


def take():
    with SessionLocal() as s:
        return queue.claim_next(s, lease_seconds=60, max_attempts=3)


def expire(session, job):
    session.execute(update(Analysis).where(Analysis.id == job.id).values(lease_until=func.now() - timedelta(seconds=1)))
    session.commit()


def test_parallel_workers_never_take_the_same_job(session):
    for i in range(20):
        add(session, video=f"video{i:06d}")
    with ThreadPoolExecutor(8) as pool:
        jobs = [j.id for j in pool.map(lambda _: take(), range(20)) if j]
    # SKIP LOCKED라서 경합 중에 빈손일 수는 있어도 겹치면 안 된다.
    while job := take():
        jobs.append(job.id)
    assert len(jobs) == len(set(jobs)) == 20


def test_same_request_at_the_same_time_creates_one_job():
    def go(_):
        with SessionLocal() as s:
            return add(s)[0].id

    with ThreadPoolExecutor(8) as pool:
        ids = set(pool.map(go, range(16)))
    assert len(ids) == 1


def test_dead_worker_is_replaced_and_cannot_overwrite(session):
    add(session)
    old = take()
    assert take() is None
    expire(session, old)
    new = take()
    assert new.id == old.id and new.attempts == 2

    with SessionLocal() as s, pytest.raises(queue.LostLease):
        queue.lock_owned(s, old.id, old.attempts)
    with SessionLocal() as s, pytest.raises(queue.LostLease):
        queue.heartbeat(s, old.id, old.attempts, "merge", 60)


def test_gives_up_after_max_attempts(session):
    add(session)
    for _ in range(3):
        expire(session, take())
    assert take() is None
    assert session.scalar(select(Analysis.status)) == "failed"


def test_retry_waits_before_running_again(session):
    add(session)
    job = take()
    with SessionLocal() as s:
        queue.fail(s, job.id, job.attempts, "x", retry=True, max_attempts=3)
    assert session.scalar(select(Analysis.status)) == "queued"
    assert take() is None  # run_after 이전
