"""공모전 때 만든 예시 분석 9개를 넣는다. 여러 번 실행해도 결과가 같다. 실행: python -m app.seed"""

import json
from datetime import datetime
from pathlib import Path

from sqlalchemy import select

from app import repository
from app.db import SessionLocal
from app.models import Analysis

SEED = Path(__file__).resolve().parent.parent / "seed"
# 분석 결과의 의견을 사람이 두 문장으로 줄인 것. 뒤의 값은 근거가 된 의견의 id다.
HEADLINES = {
    "samsung_hynix_stock": (("삼전닉스 꺾이면 다 꺾인다", ["c109"]), ("아직 절반도 안 왔다", ["c82", "c133"])),
    "newjeans_return": (
        ("다니엘 없으면 앙꼬 빠진 찐빵", ["c69", "c5"]),
        ("그래도 뉴진스는 돌아와야 한다", ["c11", "c116"]),
    ),
    "iphone_18_pro": (("329만원은 선을 넘었다", ["c84"]), ("올해 가격은 매력적이다", ["c47"])),
    "real_estate_flattening": (
        ("온 국민을 투기꾼으로 몬다", ["c151", "c132", "c150"]),
        ("정책은 중단 없이 가야 한다", ["c46"]),
    ),
    "hormuz_deployment": (
        ("명분 없는 전쟁에 파병은 안 된다", ["c58", "c2"]),
        ("동맹이면 파병해야 한다", ["c54", "c47", "c53"]),
    ),
    "president_press_conference": (("어느 것 하나 잘한 게 없다", ["c3", "c4"]), ("그래도 외교는 잘한다", ["c15"])),
    "yeosu_island_expo": (("천막 몇 개에 700억이 말이 되나", ["c64"]), ("이런 B급 감성이 좋다", ["c17"])),
}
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


def headline(slug: str, claims: list[dict]) -> dict | None:
    if slug not in HEADLINES:
        return None
    stance = {c["id"]: c["stance"] for c in claims}
    out = {}
    for side, (text, basis) in zip(("negative", "positive"), HEADLINES[slug], strict=True):
        if any(stance.get(c) != side for c in basis):
            raise ValueError(f"{slug}: {side} 문장의 근거가 분석 결과와 다릅니다")
        out[side] = {"text": text, "claims": basis}
    return out


def main() -> None:
    issues = json.loads((SEED / "comments" / "issues.json").read_text(encoding="utf-8"))
    with SessionLocal() as session:
        # 실제 화제로 목록이 채워지기 시작했으면 옛 샘플을 되살리지 않는다.
        if session.scalar(select(Analysis.id).where(Analysis.origin == "trend", Analysis.listed).limit(1)):
            print("이미 최신 화제로 운영 중이라 샘플을 넣지 않았어요")
            return
        for issue in issues:
            slug = issue["slug"]
            result = json.loads((SEED / "opinionmaps" / f"{slug}.json").read_text(encoding="utf-8"))
            comments = json.loads((SEED / "comments" / f"{slug}.json").read_text(encoding="utf-8"))
            # 주장이 몇 개 없으면 찬반 구도를 보여줄 수 없어 목록에서 뺀다.
            if len(result["claims"]) < 10:
                continue
            row = session.scalar(select(Analysis).where(Analysis.slug == slug))
            if row is None:
                row = Analysis(slug=slug, video_id=issue["video_id"], origin="seed", listed=True)
                session.add(row)
            row.topic, row.video_title = issue["label"], issue["video_title"]
            row.category = CATEGORIES.get(slug, "")
            row.origin = "seed"
            row.headline = headline(slug, result["claims"])
            row.status, row.stage = "done", "done"
            # 언제 댓글인지 속이지 않도록, 넣은 날이 아니라 마지막 댓글 날짜를 쓴다.
            row.finished_at = datetime.fromisoformat(max(c["time"] for c in comments))
            session.flush()
            repository.save_result(session, row, comments, result)
        session.commit()
        print(f"예시 분석 {len(repository.list_showcase(session))}개 준비 완료")


if __name__ == "__main__":
    main()
