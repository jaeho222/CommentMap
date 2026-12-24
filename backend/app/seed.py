"""공모전 때 만든 예시 분석 9개를 넣는다. 여러 번 실행해도 결과가 같다. 실행: python -m app.seed"""

import json
from pathlib import Path

from sqlalchemy import func, select

from app import repository
from app.db import SessionLocal
from app.models import Analysis

SEED = Path(__file__).resolve().parent.parent / "seed"
CATEGORIES = {
    "hormuz_deployment": "외교·안보",
    "samsung_hynix_stock": "경제",
    "asian_games_operation": "스포츠",
    "iphone_18_pro": "기술",
    "yeosu_island_expo": "지역",
    "north_korea_missile": "외교·안보",
    "president_press_conference": "정치",
    "real_estate_flattening": "부동산",
    "newjeans_return": "연예",
}


def main() -> None:
    issues = json.loads((SEED / "comments" / "issues.json").read_text(encoding="utf-8"))
    with SessionLocal() as session:
        for issue in issues:
            slug = issue["slug"]
            result = json.loads((SEED / "opinionmaps" / f"{slug}.json").read_text(encoding="utf-8"))
            comments = json.loads((SEED / "comments" / f"{slug}.json").read_text(encoding="utf-8"))
            # 주장이 몇 개 없으면 찬반 구도를 보여줄 수 없어 목록에서 뺀다.
            if len(result["claims"]) < 10:
                continue
            row = session.scalar(select(Analysis).where(Analysis.slug == slug))
            if row is None:
                row = Analysis(slug=slug, video_id=issue["video_id"])
                session.add(row)
            row.topic, row.video_title = issue["label"], issue["video_title"]
            row.category = CATEGORIES.get(slug, "")
            row.status, row.stage, row.finished_at = "done", "done", func.now()
            session.flush()
            repository.save_result(session, row, comments, result)
        session.commit()
        print(f"예시 분석 {len(repository.list_curated(session))}개 준비 완료")


if __name__ == "__main__":
    main()
