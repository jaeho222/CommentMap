"""분석 결과 읽기·쓰기. 분석기 출력(OpinionMap)을 표로 옮기는 일은 여기 한 곳에서만 한다."""

import math
import uuid

from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session, aliased

from app.masking import mask
from app.models import RELATION_TYPES, STANCES, Analysis, Claim, Comment, LlmCall, Relation
from app.schemas import (
    AnalysisDetail,
    AnalysisSummary,
    ClaimOut,
    Clash,
    OpsSummary,
    RelationOut,
    Side,
    StageUsage,
    StanceCounts,
)

# 댓글 1~2개로는 "반복되는 의견"이라고 말하기 어렵다.
BURIED_MIN_COMMENTS = 3


def _popular_threshold(likes: list[int]) -> int:
    """좋아요 상위 30%에 드는 최소 좋아요 수. 좋아요 0개는 인기 댓글로 치지 않는다."""
    top = sorted(likes, reverse=True)[: max(1, math.ceil(len(likes) * 0.3))]
    return max(1, top[-1]) if top else 1


def save_result(session: Session, analysis: Analysis, comments: list[dict], result: dict) -> None:
    """결과를 통째로 교체한다. 재시도로 두 번 불려도 결과가 같다."""
    for model in (Comment, Claim, Relation):
        session.execute(delete(model).where(model.analysis_id == analysis.id))

    unique = {c["id"]: c for c in comments}
    session.add_all(
        Comment(
            analysis_id=analysis.id,
            external_id=c["id"],
            text=c["text"],
            likes=c.get("likes", 0),
            published_at=c.get("time"),
        )
        for c in unique.values()
    )

    likes_by_text: dict[str, int] = {}
    for c in unique.values():
        key = c["text"].strip()
        likes_by_text[key] = max(likes_by_text.get(key, 0), c.get("likes", 0))

    popular = _popular_threshold([c.get("likes", 0) for c in unique.values()])
    kept: set[str] = set()
    for claim in result["claims"]:
        # 원문에 실제로 있는 댓글만 근거로 인정한다. 근거가 하나도 없는 주장은 저장하지 않는다.
        evidence = [
            {"text": t, "likes": likes_by_text[t.strip()]}
            for t in dict.fromkeys(claim["sample_comments"])
            if t.strip() in likes_by_text
        ]
        if not evidence or claim["stance"] not in STANCES:
            continue
        evidence.sort(key=lambda e: -e["likes"])
        kept.add(claim["id"])
        session.add(
            Claim(
                analysis_id=analysis.id,
                key=claim["id"],
                text=claim["text"],
                stance=claim["stance"],
                comment_count=claim["count"],
                likes=sum(e["likes"] for e in evidence),
                buried=claim["count"] >= BURIED_MIN_COMMENTS and evidence[0]["likes"] < popular,
                evidence=evidence,
            )
        )
    session.add_all(
        Relation(analysis_id=analysis.id, source=r["from"], target=r["to"], type=r["type"])
        for r in result["relations"]
        if r["from"] in kept and r["to"] in kept and r["from"] != r["to"] and r["type"] in RELATION_TYPES
    )


def _summaries(session: Session, analyses: list[Analysis]) -> list[AnalysisSummary]:
    ids = [a.id for a in analyses]
    comments = dict(
        session.execute(
            select(Comment.analysis_id, func.count()).where(Comment.analysis_id.in_(ids)).group_by(Comment.analysis_id)
        ).all()
    )
    stances: dict[uuid.UUID, dict[str, int]] = {}
    for analysis_id, stance, n in session.execute(
        select(Claim.analysis_id, Claim.stance, func.count())
        .where(Claim.analysis_id.in_(ids))
        .group_by(Claim.analysis_id, Claim.stance)
    ):
        stances.setdefault(analysis_id, {})[stance] = n
    return [
        AnalysisSummary(
            id=a.id,
            slug=a.slug,
            topic=a.topic,
            category=a.category,
            video_id=a.video_id,
            video_title=a.video_title,
            comment_count=comments.get(a.id, 0),
            claim_count=sum(stances.get(a.id, {}).values()),
            stances=StanceCounts(**stances.get(a.id, {})),
        )
        for a in analyses
    ]


def list_curated(session: Session) -> list[AnalysisSummary]:
    """slug가 있는 공개 분석만. 사용자가 요청한 분석은 주소를 아는 사람만 볼 수 있다."""
    rows = session.scalars(select(Analysis).where(Analysis.slug.is_not(None), Analysis.status == "done")).all()
    return sorted(_summaries(session, list(rows)), key=lambda s: -s.claim_count)


def find(session: Session, ref: str) -> Analysis | None:
    try:
        return session.get(Analysis, uuid.UUID(ref))
    except ValueError:
        return session.scalar(select(Analysis).where(Analysis.slug == ref))


def detail(session: Session, analysis: Analysis) -> AnalysisDetail:
    claims = session.scalars(
        select(Claim)
        .where(Claim.analysis_id == analysis.id)
        .order_by(Claim.comment_count.desc(), Claim.likes.desc(), Claim.id)
    ).all()
    relations = session.scalars(select(Relation).where(Relation.analysis_id == analysis.id).order_by(Relation.id))
    return AnalysisDetail(
        **_summaries(session, [analysis])[0].model_dump(),
        status=analysis.status,
        finished_at=analysis.finished_at,
        claims=[
            ClaimOut(
                id=c.key,
                text=mask(c.text),
                stance=c.stance,
                comment_count=c.comment_count,
                likes=c.likes,
                buried=c.buried,
                evidence=[{**e, "text": mask(e["text"])} for e in c.evidence],
            )
            for c in claims
        ],
        relations=[RelationOut(source=r.source, target=r.target, type=r.type) for r in relations],
    )


# 첫 화면에 크게 싣는 문장이라 한눈에 읽히는 길이만 쓴다.
HEADLINE_LENGTH = (8, 34)


def list_clashes(session: Session) -> list[Clash]:
    """공개 분석마다 하나씩. 양쪽 다 공감을 얻은 충돌이 앞에 오도록 적은 쪽 좋아요를 기준으로 고른다."""
    neg, pos = aliased(Claim), aliased(Claim)
    readable = [func.length(c.text).between(*HEADLINE_LENGTH) for c in (neg, pos)]
    joined = or_(
        and_(Relation.source == neg.key, Relation.target == pos.key),
        and_(Relation.source == pos.key, Relation.target == neg.key),
    )
    order = (func.least(neg.likes, pos.likes).desc(), (neg.likes + pos.likes).desc(), neg.id, pos.id)
    rows = session.execute(
        select(Analysis, neg, pos)
        .ext(distinct_on(Analysis.id))
        .join(Relation, Relation.analysis_id == Analysis.id)
        .join(neg, and_(neg.analysis_id == Analysis.id, neg.stance == "negative"))
        .join(pos, and_(pos.analysis_id == Analysis.id, pos.stance == "positive"))
        .where(Analysis.slug.is_not(None), Analysis.status == "done", Relation.type == "attack", joined, *readable)
        .order_by(Analysis.id, *order)
    ).all()

    def side(c: Claim) -> Side:
        return Side(text=mask(c.text), comment_count=c.comment_count, likes=c.likes)

    rows = sorted(rows, key=lambda r: (-min(r[1].likes, r[2].likes), r[0].slug))
    return [
        Clash(slug=a.slug, topic=a.topic, video_id=a.video_id, negative=side(n), positive=side(p)) for a, n, p in rows
    ]


def spent_today(session: Session) -> float:
    today = func.date_trunc("day", func.now())
    return float(
        session.scalar(select(func.coalesce(func.sum(LlmCall.cost_usd), 0)).where(LlmCall.created_at >= today))
    )


def ops_summary(session: Session, daily_budget_usd: float) -> OpsSummary:
    def pct(p: float):
        return func.coalesce(func.percentile_cont(p).within_group(LlmCall.latency_ms), 0)

    rows = session.execute(
        select(
            LlmCall.stage,
            func.count(),
            func.count(LlmCall.error),
            func.sum(LlmCall.input_tokens),
            func.sum(LlmCall.output_tokens),
            pct(0.5),
            pct(0.95),
            func.sum(LlmCall.cost_usd),
        )
        .group_by(LlmCall.stage)
        .order_by(func.sum(LlmCall.cost_usd).desc())
    )
    return OpsSummary(
        spent_today_usd=spent_today(session),
        daily_budget_usd=daily_budget_usd,
        queue=dict(session.execute(select(Analysis.status, func.count()).group_by(Analysis.status)).all()),
        stages=[
            StageUsage(
                stage=r[0],
                calls=r[1],
                failures=r[2],
                input_tokens=r[3],
                output_tokens=r[4],
                p50_ms=round(r[5]),
                p95_ms=round(r[6]),
                cost_usd=float(r[7]),
            )
            for r in rows
        ],
    )
