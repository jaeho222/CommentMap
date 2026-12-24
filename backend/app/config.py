from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://commentmap:commentmap@localhost:5432/commentmap"

    # 비용 통제: 하루 LLM 지출이 이 금액에 닿으면 새 분석을 받지 않는다.
    daily_budget_usd: float = 1.0
    hourly_limit_per_client: int = 5
    client_hash_salt: str = "change-me"
    reuse_hours: int = 24

    # 첫 화면 예시 자동 교체
    showcase_slots: int = 8
    trend_every_hours: int = 6
    trend_picks: int = 2
    trend_min_comments: int = 200
    trend_max_comments: int = 300
    retention_days: int = 30

    lease_seconds: int = 300
    max_attempts: int = 3
    poll_seconds: float = 2.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
