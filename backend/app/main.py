import hashlib
from datetime import timedelta

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app import queue, repository
from app.config import Settings, get_settings
from app.db import get_session
from app.models import Analysis
from app.schemas import AnalysisCreate, AnalysisDetail, AnalysisStatus, AnalysisSummary, Clash, OpsSummary
from app.video import parse_video_id

app = FastAPI(title="CommentMap API", version="2.0.0")


def client_hash(request: Request, settings: Settings) -> str:
    """IP는 저장하지 않고 해시만 남긴다. API는 웹 서버 뒤에만 두므로 전달 헤더를 믿는다."""
    ip = request.headers.get("x-client-ip") or (request.client.host if request.client else "unknown")
    return hashlib.sha256(f"{settings.client_hash_salt}:{ip}".encode()).hexdigest()


@app.get("/api/health")
def health(session: Session = Depends(get_session)) -> dict[str, str]:
    session.execute(text("select 1"))
    return {"status": "ok"}


@app.get("/api/analyses")
def list_analyses(session: Session = Depends(get_session)) -> list[AnalysisSummary]:
    return repository.list_showcase(session)


@app.get("/api/clashes")
def list_clashes(session: Session = Depends(get_session)) -> list[Clash]:
    return repository.list_clashes(session)


@app.post("/api/analyses", status_code=202)
def create_analysis(
    body: AnalysisCreate,
    request: Request,
    response: Response,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> AnalysisStatus:
    video_id = parse_video_id(body.url)
    if video_id is None:
        raise HTTPException(422, "YouTube 영상 주소가 아니에요. 예: https://youtu.be/영상ID")

    who = client_hash(request, settings)
    recent = session.scalar(
        select(func.count()).where(Analysis.client_hash == who, Analysis.created_at > func.now() - timedelta(hours=1))
    )
    if recent >= settings.hourly_limit_per_client:
        raise HTTPException(429, f"한 시간에 {settings.hourly_limit_per_client}개까지 분석할 수 있어요.")
    if repository.spent_today(session) >= settings.daily_budget_usd:
        raise HTTPException(503, "오늘 쓸 수 있는 분석 예산을 다 썼어요. 내일 다시 요청해 주세요.")

    analysis, reused = queue.enqueue(
        session,
        video_id=video_id,
        topic=body.topic.strip(),
        max_comments=body.max_comments,
        client_hash=who,
        reuse_hours=settings.reuse_hours,
    )
    response.headers["Location"] = f"/api/analyses/{analysis.id}/status"
    return AnalysisStatus.model_validate(analysis, from_attributes=True).model_copy(update={"reused": reused})


def _get(ref: str, session: Session) -> Analysis:
    if analysis := repository.find(session, ref):
        return analysis
    raise HTTPException(404, "분석을 찾을 수 없어요.")


@app.get("/api/analyses/{ref}/status")
def get_status(ref: str, session: Session = Depends(get_session)) -> AnalysisStatus:
    return AnalysisStatus.model_validate(_get(ref, session), from_attributes=True)


@app.get("/api/analyses/{ref}")
def get_analysis(ref: str, session: Session = Depends(get_session)) -> AnalysisDetail:
    return repository.detail(session, _get(ref, session))


@app.post("/api/analyses/{ref}/visit", status_code=204)
def add_visit(
    ref: str,
    request: Request,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> None:
    analysis = _get(ref, session)
    if analysis.listed:
        repository.add_visit(session, analysis.id, client_hash(request, settings))


@app.get("/api/ops")
def get_ops(session: Session = Depends(get_session), settings: Settings = Depends(get_settings)) -> OpsSummary:
    return repository.ops_summary(session, settings.daily_budget_usd)
