"""첫 화면의 예시 목록. 새 화제가 들어오면 관심도가 가장 낮은 예시를 내린다."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, or_, select, text
from sqlalchemy.orm import Session

from app.interest import interest
from app.models import Analysis, Claim, Visit

MIN_CLAIMS = 10
_LOCK = 72019


def lock(session: Session) -> None:
    """목록을 바꾸는 일은 한 번에 하나씩. 커밋하거나 롤백하면 풀린다."""
    session.execute(text("select pg_advisory_xact_lock(:key)"), {"key": _LOCK})


def scores(session: Session, analyses: list[Analysis]) -> dict:
    ids = [a.id for a in analyses]
    visits = dict(
        session.execute(
            select(Visit.analysis_id, func.count())
            .where(Visit.analysis_id.in_(ids), Visit.day > func.current_date() - 7)
            .group_by(Visit.analysis_id)
        ).all()
    )
    stances: dict = {}
    for analysis_id, stance, n in session.execute(
        select(Claim.analysis_id, Claim.stance, func.count())
        .where(Claim.analysis_id.in_(ids))
        .group_by(Claim.analysis_id, Claim.stance)
    ):
        stances.setdefault(analysis_id, {})[stance] = n
    now = datetime.now(UTC)
    return {
        a.id: interest(
            search_volume=a.search_volume,
            visits=visits.get(a.id, 0),
            negative=stances.get(a.id, {}).get("negative", 0),
            positive=stances.get(a.id, {}).get("positive", 0),
            age_days=(now - a.finished_at).total_seconds() / 86400,
        )
        for a in analyses
    }


def listed(session: Session) -> list[Analysis]:
    return list(session.scalars(select(Analysis).where(Analysis.listed, Analysis.status == "done")))


def promote(session: Session, candidate: Analysis, slots: int) -> bool:
    """자리가 있으면 올리고, 없으면 관심도가 가장 낮은 예시보다 높을 때만 바꾼다. 커밋은 호출한 쪽이 한다."""
    lock(session)
    session.flush()
    if session.scalar(select(func.count()).where(Claim.analysis_id == candidate.id)) < MIN_CLAIMS:
        return False
    current = [a for a in listed(session) if a.id != candidate.id]
    # 같은 화제의 예전 분석은 새 분석으로 바꾼다.
    same = [a for a in current if candidate.trend_keyword and a.trend_keyword == candidate.trend_keyword]
    if same:
        for a in same:
            a.listed = False
    elif len(current) >= slots:
        rank = scores(session, [*current, candidate])
        lowest = min(current, key=lambda a: (rank[a.id], a.finished_at))
        if rank[candidate.id] <= rank[lowest.id]:
            return False
        lowest.listed = False
    candidate.listed = True
    return True


def purge(session: Session, retention_days: int) -> int:
    """유튜브에서 받은 데이터는 30일을 넘겨 보관하지 않는다. 아직 걸려 있는 샘플은 새 화제가 채워질 때까지 남긴다."""
    old = func.coalesce(Analysis.finished_at, Analysis.created_at) < func.now() - timedelta(days=retention_days)
    result = session.execute(
        delete(Analysis).where(
            old, Analysis.status.in_(("done", "failed")), or_(Analysis.origin != "seed", ~Analysis.listed)
        )
    )
    session.execute(delete(Visit).where(Visit.day <= func.current_date() - 7))
    session.commit()
    return result.rowcount
