"""Offline unit tests for JWT authentication and PostgreSQL-backed auth routes."""

from collections.abc import AsyncGenerator
from datetime import timedelta

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.db.models import User
from app.db.session import get_db_session
from app.main import create_app


class _FakeAsyncSession:
    """In-memory async session stub for offline unit testing."""

    def __init__(self, users: dict[str, User] | None = None) -> None:
        self.users = users or {}
        self._pending: list[User] = []

    async def scalar(self, statement: object) -> User | None:
        # Inspect compiled bind params to match email lookup cleanly offline.
        compiled = statement.compile()  # type: ignore[attr-defined]
        email = next(iter(compiled.params.values()), None)
        return self.users.get(email) if isinstance(email, str) else None

    def add(self, obj: User) -> None:
        self._pending.append(obj)

    async def commit(self) -> None:
        for obj in self._pending:
            if not obj.id:
                obj.id = "user-1"
            if obj.is_active is None:
                obj.is_active = True
            self.users[obj.email] = obj
        self._pending.clear()

    async def refresh(self, _obj: User) -> None:
        return None


def _test_settings() -> Settings:
    return Settings(
        jwt_secret_key="unit-test-secret-key-at-least-32-bytes",
        jwt_algorithm="HS256",
        jwt_access_token_expire_minutes=30,
    )


def _build_client(fake_session: _FakeAsyncSession) -> TestClient:
    app = create_app()
    app.dependency_overrides[get_settings] = _test_settings

    async def _override_db() -> AsyncGenerator[_FakeAsyncSession, None]:
        yield fake_session

    app.dependency_overrides[get_db_session] = _override_db  # type: ignore[index]
    return TestClient(app)


def test_password_hash_and_verify() -> None:
    hashed = hash_password("StrongPass123!")
    assert hashed != "StrongPass123!"
    assert verify_password("StrongPass123!", hashed) is True
    assert verify_password("WrongPass!", hashed) is False


def test_create_and_decode_token() -> None:
    settings = _test_settings()
    token = create_access_token("owner@marginguard.local", "owner", settings)
    payload = decode_access_token(token, settings)
    assert payload.sub == "owner@marginguard.local"
    assert payload.role == "owner"


def test_expired_token_raises_401() -> None:
    settings = _test_settings()
    token = create_access_token(
        "owner@marginguard.local",
        "owner",
        settings,
        expires_delta=timedelta(seconds=-10),
    )
    with pytest.raises(HTTPException) as exc_info:
        decode_access_token(token, settings)
    assert exc_info.value.status_code == 401


def test_register_login_and_me_endpoint_flow() -> None:
    fake_db = _FakeAsyncSession()
    client = _build_client(fake_db)

    reg_resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "Owner@MarginGuard.local",
            "password": "ChangeMe123!",
            "role": "owner",
        },
    )
    assert reg_resp.status_code == 201
    assert reg_resp.json()["email"] == "owner@marginguard.local"
    assert reg_resp.json()["role"] == "owner"

    dup_resp = client.post(
        "/api/v1/auth/register",
        json={"email": "owner@marginguard.local", "password": "ChangeMe123!"},
    )
    assert dup_resp.status_code == 409

    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "owner@marginguard.local", "password": "ChangeMe123!"},
    )
    assert login_resp.status_code == 200
    body = login_resp.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]

    me_resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json() == {"id": None, "email": "owner@marginguard.local", "role": "owner"}


def test_me_without_token_returns_401() -> None:
    client = _build_client(_FakeAsyncSession())
    resp = client.get("/api/v1/auth/me")
    assert resp.status_code == 401
