import os

os.environ["DATABASE_URL"] = os.getenv(
    "TEST_DATABASE_URL", "postgresql+psycopg://commentmap:commentmap@localhost:5432/commentmap_test"
)

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.config import Settings, get_settings
from app.db import SessionLocal, engine
from app.main import app
from app.models import Base


@pytest.fixture(scope="session", autouse=True)
def schema():
    # 테스트가 실수로 개발 DB를 비우지 않게 막는다.
    assert engine.url.database.endswith("_test"), "테스트 DB 이름은 _test로 끝나야 합니다"
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


@pytest.fixture(autouse=True)
def clean(schema):
    yield
    with engine.begin() as c:
        c.execute(text("TRUNCATE analyses, llm_calls, trend_runs RESTART IDENTITY CASCADE"))


@pytest.fixture
def session():
    with SessionLocal() as s:
        yield s


@pytest.fixture
def settings():
    return Settings(hourly_limit_per_client=2, daily_budget_usd=1.0)


@pytest.fixture
def client(settings):
    app.dependency_overrides[get_settings] = lambda: settings
    yield TestClient(app)
    app.dependency_overrides.clear()
