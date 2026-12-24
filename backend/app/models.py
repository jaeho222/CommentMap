import uuid
from datetime import date, datetime

from sqlalchemy import CheckConstraint, ForeignKey, Index, Numeric, Text, UniqueConstraint, func, text
from sqlalchemy.dialects.postgresql import JSONB, TIMESTAMP
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

STATUSES = ("queued", "running", "done", "failed")
ORIGINS = ("user", "trend", "seed")
STANCES = ("positive", "negative", "neutral")
RELATION_TYPES = ("support", "attack", "related")


def _in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


class Base(DeclarativeBase):
    type_annotation_map = {datetime: TIMESTAMP(timezone=True), str: Text}


class Analysis(Base):
    """분석 결과이자 작업 큐의 한 줄. 워커는 status·lease_until로 작업을 집는다."""

    __tablename__ = "analyses"
    __table_args__ = (
        CheckConstraint(_in("status", STATUSES), name="analyses_status_check"),
        CheckConstraint(_in("origin", ORIGINS), name="analyses_origin_check"),
        Index("ix_analyses_listed", "listed", postgresql_where=text("listed")),
        Index("ix_analyses_queue", "created_at", postgresql_where=text("status IN ('queued', 'running')")),
        # 같은 요청이 동시에 두 번 들어와도 진행 중인 분석은 하나만 존재한다.
        Index(
            "uq_analyses_inflight",
            "video_id",
            "topic",
            "max_comments",
            unique=True,
            postgresql_where=text("status IN ('queued', 'running')"),
        ),
        Index("ix_analyses_client", "client_hash", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    slug: Mapped[str | None] = mapped_column(unique=True)
    video_id: Mapped[str]
    video_title: Mapped[str] = mapped_column(default="")
    topic: Mapped[str] = mapped_column(default="")
    category: Mapped[str] = mapped_column(default="")
    max_comments: Mapped[int] = mapped_column(default=100)
    client_hash: Mapped[str | None]

    origin: Mapped[str] = mapped_column(default="user", server_default="user")
    # 첫 화면의 예시 목록에 올라 있는지
    listed: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    # 구글 트렌드 검색량 구간의 하한 (예: "2000+" → 2000)
    search_volume: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    trend_keyword: Mapped[str | None]
    # {"negative": {"text", "claims"}, "positive": {...}} 첫 화면에 거는 두 문장과 그 근거
    headline: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))

    status: Mapped[str] = mapped_column(default="queued")
    stage: Mapped[str] = mapped_column(default="queued")
    error: Mapped[str | None]
    attempts: Mapped[int] = mapped_column(default=0)
    run_after: Mapped[datetime] = mapped_column(server_default=func.now())
    lease_until: Mapped[datetime | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    finished_at: Mapped[datetime | None]


class Visit(Base):
    """하루에 한 사람은 한 번만 센다. IP는 저장하지 않고 해시만 남긴다."""

    __tablename__ = "visits"

    analysis_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("analyses.id", ondelete="CASCADE"), primary_key=True)
    day: Mapped[date] = mapped_column(primary_key=True, server_default=func.current_date())
    client_hash: Mapped[str] = mapped_column(primary_key=True)


class TrendRun(Base):
    __tablename__ = "trend_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    started_at: Mapped[datetime] = mapped_column(server_default=func.now())
    queued: Mapped[int] = mapped_column(default=0)
    error: Mapped[str | None]


class Comment(Base):
    __tablename__ = "comments"
    __table_args__ = (UniqueConstraint("analysis_id", "external_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    analysis_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("analyses.id", ondelete="CASCADE"))
    external_id: Mapped[str]
    text: Mapped[str]
    likes: Mapped[int] = mapped_column(default=0)
    published_at: Mapped[datetime | None]


class Claim(Base):
    __tablename__ = "claims"
    __table_args__ = (
        UniqueConstraint("analysis_id", "key"),
        CheckConstraint(_in("stance", STANCES), name="claims_stance_check"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    analysis_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("analyses.id", ondelete="CASCADE"))
    key: Mapped[str]
    text: Mapped[str]
    stance: Mapped[str]
    comment_count: Mapped[int]
    # 근거 댓글의 좋아요 합. 댓글 수만으로는 순위가 거의 갈리지 않아 함께 쓴다.
    likes: Mapped[int] = mapped_column(default=0)
    # 여러 댓글에서 반복되지만 좋아요 상위 댓글에는 없는 의견
    buried: Mapped[bool] = mapped_column(default=False)
    evidence: Mapped[list] = mapped_column(JSONB, default=list)


class Relation(Base):
    __tablename__ = "relations"
    __table_args__ = (CheckConstraint(_in("type", RELATION_TYPES), name="relations_type_check"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    analysis_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("analyses.id", ondelete="CASCADE"), index=True)
    source: Mapped[str]
    target: Mapped[str]
    type: Mapped[str]


class LlmCall(Base):
    """LLM 호출 1회 = 1행. 비용 상한과 운영 화면이 모두 이 표를 읽는다."""

    __tablename__ = "llm_calls"
    __table_args__ = (Index("ix_llm_calls_created", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    analysis_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("analyses.id", ondelete="SET NULL"))
    stage: Mapped[str]
    model: Mapped[str]
    input_tokens: Mapped[int] = mapped_column(default=0)
    output_tokens: Mapped[int] = mapped_column(default=0)
    latency_ms: Mapped[int] = mapped_column(default=0)
    cost_usd: Mapped[float] = mapped_column(Numeric(12, 6), default=0)
    error: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
