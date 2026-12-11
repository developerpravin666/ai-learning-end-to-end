"""Offline unit tests for Gemini multimodal extraction and /api/v1/invoices/extract."""

from datetime import date
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.agents.schemas import ExtractedInvoice, LineItem
from app.api.routes_invoices import get_invoice_extractor
from app.core.config import Settings, get_settings
from app.core.llm import GeminiInvoiceExtractor, LLMExtractionError
from app.core.security import create_access_token
from app.main import create_app


def _sample_extracted_invoice() -> ExtractedInvoice:
    return ExtractedInvoice(
        vendor_name="Fresh Dairy Suppliers",
        gstin="27AABCU9603R1ZM",
        invoice_number="INV-501",
        invoice_date=date(2026, 12, 10),
        subtotal=1000.0,
        gst_total=50.0,
        grand_total=1050.0,
        line_items=[
            LineItem(
                raw_name="Amul Paneer 1kg",
                normalized_name="paneer",
                quantity=3.0,
                unit="kg",
                unit_price=333.33,
                gst_pct=5.0,
                line_total=1050.0,
            )
        ],
    )


def _test_settings() -> Settings:
    return Settings(
        gemini_api_key="test-gemini-key",
        gemini_model="gemini-2.5-flash",
        llm_timeout_seconds=5,
        llm_max_retries=2,
        max_upload_mb=1,
        jwt_secret_key="unit-test-secret-key-at-least-32-bytes",
    )


class _FakeAsyncModels:
    def __init__(self, outcomes: list[object]) -> None:
        self._outcomes = outcomes
        self.calls = 0

    async def generate_content(self, **_kwargs: object) -> object:
        self.calls += 1
        outcome = self._outcomes[self.calls - 1]
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def _fake_client(outcomes: list[object]) -> SimpleNamespace:
    models = _FakeAsyncModels(outcomes)
    return SimpleNamespace(aio=SimpleNamespace(models=models))


@pytest.mark.asyncio
async def test_extractor_parses_structured_invoice() -> None:
    expected = _sample_extracted_invoice()
    response = SimpleNamespace(
        parsed=expected,
        usage_metadata=SimpleNamespace(
            prompt_token_count=120, candidates_token_count=85, total_token_count=205
        ),
    )
    extractor = GeminiInvoiceExtractor(
        settings=_test_settings(),
        client=_fake_client([response]),  # type: ignore[arg-type]
    )
    result = await extractor.extract_invoice(b"fake-jpeg-bytes", "image/jpeg")
    assert result.invoice_number == "INV-501"
    assert result.line_items[0].normalized_name == "paneer"


@pytest.mark.asyncio
async def test_extractor_retries_on_transient_timeout() -> None:
    expected = _sample_extracted_invoice()
    response = SimpleNamespace(parsed=expected, usage_metadata=None)
    client = _fake_client([TimeoutError("timed out"), response])
    extractor = GeminiInvoiceExtractor(
        settings=_test_settings(),
        client=client,  # type: ignore[arg-type]
    )
    result = await extractor.extract_invoice(b"fake-jpeg-bytes", "image/jpeg")
    assert result.invoice_number == "INV-501"
    assert client.aio.models.calls == 2


@pytest.mark.asyncio
async def test_extractor_raises_when_api_key_missing() -> None:
    settings = Settings(gemini_api_key="")
    extractor = GeminiInvoiceExtractor(settings=settings)
    with pytest.raises(LLMExtractionError):
        await extractor.extract_invoice(b"fake-bytes", "image/jpeg")


def _auth_header(settings: Settings) -> dict[str, str]:
    token = create_access_token("manager@marginguard.local", "store_manager", settings)
    return {"Authorization": f"Bearer {token}"}


def test_extract_endpoint_requires_auth() -> None:
    app = create_app()
    app.dependency_overrides[get_settings] = _test_settings
    client = TestClient(app)

    resp = client.post(
        "/api/v1/invoices/extract",
        files={"file": ("bill.jpg", b"abc", "image/jpeg")},
    )
    assert resp.status_code == 401


def test_extract_endpoint_rejects_invalid_mime_type() -> None:
    settings = _test_settings()
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: settings
    client = TestClient(app)

    resp = client.post(
        "/api/v1/invoices/extract",
        headers=_auth_header(settings),
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert resp.status_code == 400


def test_extract_endpoint_rejects_oversized_file() -> None:
    settings = _test_settings()
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: settings
    client = TestClient(app)

    oversized = b"x" * (1024 * 1024 + 10)
    resp = client.post(
        "/api/v1/invoices/extract",
        headers=_auth_header(settings),
        files={"file": ("bill.jpg", oversized, "image/jpeg")},
    )
    assert resp.status_code == 413


def test_extract_endpoint_returns_extracted_invoice() -> None:
    settings = _test_settings()
    expected = _sample_extracted_invoice()
    response = SimpleNamespace(parsed=expected, usage_metadata=None)
    fake_extractor = GeminiInvoiceExtractor(
        settings=settings,
        client=_fake_client([response]),  # type: ignore[arg-type]
    )

    app = create_app()
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_invoice_extractor] = lambda: fake_extractor
    client = TestClient(app)

    resp = client.post(
        "/api/v1/invoices/extract",
        headers=_auth_header(settings),
        files={"file": ("bill.jpg", b"fake-jpeg-bytes", "image/jpeg")},
    )
    assert resp.status_code == 200
    assert resp.json()["invoice_number"] == "INV-501"
    assert resp.json()["grand_total"] == 1050.0

