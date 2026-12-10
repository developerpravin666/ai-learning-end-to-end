"""Offline unit tests for SQLAlchemy ORM models and /ready database probe."""

from collections.abc import AsyncGenerator

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.db.models import (
    AuditAlert,
    Base,
    GstKnowledgeChunk,
    Invoice,
    InvoiceLineItem,
    User,
    Vendor,
)
from app.db.session import get_db_session
from app.main import create_app


class _HealthySession:
    async def execute(self, _stmt: object) -> None:
        return None


class _BrokenSession:
    async def execute(self, _stmt: object) -> None:
        raise OperationalError("SELECT 1", {}, Exception("connection refused"))


def test_all_expected_tables_registered() -> None:
    expected = {
        "users",
        "vendors",
        "invoices",
        "invoice_line_items",
        "audit_alerts",
        "gst_knowledge_chunks",
    }
    assert expected.issubset(set(Base.metadata.tables.keys()))
    assert User.__tablename__ == "users"
    assert Vendor.__tablename__ == "vendors"
    assert Invoice.__tablename__ == "invoices"
    assert InvoiceLineItem.__tablename__ == "invoice_line_items"
    assert AuditAlert.__tablename__ == "audit_alerts"
    assert "embedding" in GstKnowledgeChunk.__table__.columns
    assert "tsv" in GstKnowledgeChunk.__table__.columns


def test_ready_returns_200_when_db_healthy() -> None:
    app = create_app()

    async def _override_db() -> AsyncGenerator[_HealthySession, None]:
        yield _HealthySession()

    app.dependency_overrides[get_db_session] = _override_db  # type: ignore[index]
    client = TestClient(app)

    resp = client.get("/ready")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ready"


def test_ready_returns_503_when_db_unavailable() -> None:
    app = create_app()

    async def _override_db() -> AsyncGenerator[_BrokenSession, None]:
        yield _BrokenSession()

    app.dependency_overrides[get_db_session] = _override_db  # type: ignore[index]
    client = TestClient(app)

    resp = client.get("/ready")
    assert resp.status_code == 503
    assert resp.json()["detail"] == "Database is unavailable."
