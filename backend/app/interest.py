"""관심도: 어떤 예시를 남기고 어떤 예시를 바꿀지 정하는 0~100점.

유튜브 조회수나 댓글 수는 일부러 쓰지 않는다. 유튜브 정책이 API 데이터로 새 지표를 만드는 것을 제한한다.
"""

import math

HALF_LIFE_DAYS = 3


def interest(*, search_volume: int, visits: int, negative: int, positive: int, age_days: float) -> float:
    buzz = min(1.0, math.log10(1 + search_volume) / 5)  # 검색 10만 회면 만점
    seen = min(1.0, math.log10(1 + visits) / 3)  # 최근 7일 방문 1,000명이면 만점
    contest = min(negative, positive) / max(negative, positive, 1)  # 의견이 팽팽할수록 이 서비스에 맞는다
    freshness = 0.5 ** (max(0.0, age_days) / HALF_LIFE_DAYS)
    return round(100 * freshness * (0.5 * buzz + 0.3 * seen + 0.2 * contest), 1)
