"""Offline unit tests for JWT authentication and password hashing."""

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
from app.main import create_app


def _test_settings() -> Settings:
    return Settings(
        jwt_secret_key="unit-test-secret-key-at-least-32-bytes",
        jwt_algorithm="HS256",
        jwt_access_token_expire_minutes=30,
    )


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


def test_login_and_me_endpoint_flow() -> None:
    app = create_app()
    app.dependency_overrides[get_settings] = _test_settings
    client = TestClient(app)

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
    assert me_resp.json() == {"email": "owner@marginguard.local", "role": "owner"}


def test_me_without_token_returns_401() -> None:
    app = create_app()
    app.dependency_overrides[get_settings] = _test_settings
    client = TestClient(app)

    resp = client.get("/api/v1/auth/me")
    assert resp.status_code == 401
