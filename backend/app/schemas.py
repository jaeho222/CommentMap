import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

Stance = Literal["positive", "negative", "neutral"]
Status = Literal["queued", "running", "done", "failed"]


class AnalysisCreate(BaseModel):
    url: str = Field(min_length=1, max_length=300, description="YouTube 영상 주소")
    topic: str = Field(default="", max_length=100, description="찬반을 가를 주제. 비우면 영상 제목을 쓴다")
    max_comments: int = Field(default=100, ge=10, le=500)


class StanceCounts(BaseModel):
    positive: int = 0
    negative: int = 0
    neutral: int = 0


class AnalysisSummary(BaseModel):
    id: uuid.UUID
    slug: str | None
    listed: bool
    origin: Literal["user", "trend", "seed"]
    finished_at: datetime | None
    interest: float = Field(description="예시 목록의 순서와 교체를 정하는 0~100점")
    topic: str
    category: str
    video_id: str
    video_title: str
    comment_count: int
    claim_count: int
    stances: StanceCounts


class AnalysisStatus(BaseModel):
    id: uuid.UUID
    status: Status
    stage: str
    error: str | None
    reused: bool = False


class Evidence(BaseModel):
    text: str
    likes: int


class ClaimOut(BaseModel):
    id: str
    text: str
    stance: Stance
    comment_count: int
    likes: int
    buried: bool
    evidence: list[Evidence]


class RelationOut(BaseModel):
    source: str
    target: str
    type: Literal["support", "attack", "related"]


class Side(BaseModel):
    text: str
    basis: int = Field(description="이 문장으로 줄인 의견 수")


class Clash(BaseModel):
    """한 댓글창의 의견을 맞서는 두 문장으로 줄인 것."""

    id: uuid.UUID
    topic: str
    video_id: str
    negative: Side
    positive: Side


class AnalysisDetail(AnalysisSummary):
    status: Status
    claims: list[ClaimOut]
    relations: list[RelationOut]


class StageUsage(BaseModel):
    stage: str
    calls: int
    failures: int
    input_tokens: int
    output_tokens: int
    p50_ms: int
    p95_ms: int
    cost_usd: float


class OpsSummary(BaseModel):
    spent_today_usd: float
    daily_budget_usd: float
    queue: dict[str, int]
    stages: list[StageUsage]
