"""Pytest fixtures: isolated PostgreSQL test database and API client."""

from __future__ import annotations

import os

os.environ.setdefault(
    "DATABASE_URL", "postgresql+psycopg://focus:focus-local@127.0.0.1:5432/focus_test"
)
os.environ.setdefault("SECRET_KEY", "test-secret-key-not-for-production")
os.environ.setdefault("RATE_LIMIT_ATTEMPTS", "1000")
# Детерминированный код сброса: иначе тесты не смогли бы его прочитать.
os.environ.setdefault("RESET_CODE_STATIC", "246810")
os.environ.setdefault("APP_TIMEZONE", "UTC")
os.environ.setdefault("FRONTEND_BASE_URL", "http://testserver")
os.environ.setdefault("ENVIRONMENT", "test")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.security import limiter  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def prepare_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(autouse=True)
def clean_database():
    limiter.clear()
    with SessionLocal() as db:
        db.execute(
            text(
                "TRUNCATE TABLE password_reset_tokens, focus_sessions, tasks, users "
                "RESTART IDENTITY CASCADE"
            )
        )
        db.commit()
    yield
    limiter.clear()


@pytest.fixture()
def client():
    with TestClient(app, base_url="http://testserver") as test_client:
        yield test_client


@pytest.fixture()
def db():
    with SessionLocal() as session:
        yield session


@pytest.fixture()
def user_payload():
    return {
        "email": "student@example.com",
        "password": "FocusPass123",
        "display_name": "Анна",
    }


@pytest.fixture()
def auth(client, user_payload):
    response = client.post("/api/auth/register", json=user_payload)
    assert response.status_code == 201, response.text
    token = response.json()["access_token"]
    return {"headers": {"Authorization": f"Bearer {token}"}, "json": response.json()}


@pytest.fixture()
def second_user(client):
    response = client.post(
        "/api/auth/register",
        json={
            "email": "second@example.com",
            "password": "SecondPass123",
            "display_name": "Борис",
        },
    )
    token = response.json()["access_token"]
    return {"headers": {"Authorization": f"Bearer {token}"}, "json": response.json()}
