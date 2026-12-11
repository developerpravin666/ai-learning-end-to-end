"""Async Google Gemini client with structured outputs, timeouts, retries, and token logging."""

import asyncio
import logging
import time
from typing import Any

from google import genai
from google.genai import errors as genai_errors
from google.genai import types

from app.agents.prompts import INVOICE_EXTRACTION_PROMPT, INVOICE_EXTRACTION_PROMPT_VERSION
from app.agents.schemas import ExtractedInvoice
from app.core.config import Settings

logger = logging.getLogger(__name__)


class LLMExtractionError(Exception):
    """Raised when multimodal invoice extraction fails after bounded retries."""


def _is_transient_error(exc: Exception) -> bool:
    """Return True for rate-limit (429) or transient 5xx/network errors."""
    if isinstance(exc, (TimeoutError, asyncio.TimeoutError)):
        return True
    if isinstance(exc, genai_errors.APIError):
        return exc.code in {429, 500, 502, 503, 504}
    return False


def _extract_token_usage(response: Any) -> dict[str, int]:
    """Safely read token counts from a Gemini response object."""
    usage = getattr(response, "usage_metadata", None)
    if usage is None:
        return {"prompt_tokens": 0, "output_tokens": 0, "total_tokens": 0}
    return {
        "prompt_tokens": int(getattr(usage, "prompt_token_count", 0) or 0),
        "output_tokens": int(getattr(usage, "candidates_token_count", 0) or 0),
        "total_tokens": int(getattr(usage, "total_token_count", 0) or 0),
    }


class GeminiInvoiceExtractor:
    """Extracts structured ExtractedInvoice payloads from raw bill images/PDFs."""

    def __init__(self, settings: Settings, client: genai.Client | None = None) -> None:
        self._settings = settings
        self._client = client

    def _get_client(self) -> genai.Client:
        if self._client is not None:
            return self._client
        if not self._settings.gemini_api_key.strip():
            raise LLMExtractionError("GEMINI_API_KEY is not configured.")
        self._client = genai.Client(api_key=self._settings.gemini_api_key)
        return self._client

    async def extract_invoice(
        self,
        file_bytes: bytes,
        mime_type: str,
        max_output_tokens: int = 2048,
    ) -> ExtractedInvoice:
        """Send raw bill bytes to Gemini and return a validated ExtractedInvoice."""
        client = self._get_client()
        contents = [
            types.Part.from_bytes(data=file_bytes, mime_type=mime_type),
            INVOICE_EXTRACTION_PROMPT,
        ]
        config = types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ExtractedInvoice,
            temperature=0.0,
            max_output_tokens=max_output_tokens,
        )

        last_exc: Exception | None = None
        for attempt in range(1, self._settings.llm_max_retries + 1):
            started = time.perf_counter()
            try:
                response = await asyncio.wait_for(
                    client.aio.models.generate_content(
                        model=self._settings.gemini_model,
                        contents=contents,
                        config=config,
                    ),
                    timeout=float(self._settings.llm_timeout_seconds),
                )
                latency_ms = round((time.perf_counter() - started) * 1000, 2)
                tokens = _extract_token_usage(response)
                logger.info(
                    "Gemini extraction succeeded "
                    "(model=%s, prompt_version=%s, latency_ms=%.2f, tokens=%s)",
                    self._settings.gemini_model,
                    INVOICE_EXTRACTION_PROMPT_VERSION,
                    latency_ms,
                    tokens,
                )
                parsed = getattr(response, "parsed", None)
                if isinstance(parsed, ExtractedInvoice):
                    return parsed
                text_payload = getattr(response, "text", None)
                if not text_payload:
                    raise LLMExtractionError("Empty structured response from Gemini.")
                return ExtractedInvoice.model_validate_json(text_payload)
            except Exception as exc:
                last_exc = exc
                if attempt < self._settings.llm_max_retries and _is_transient_error(exc):
                    backoff = 0.5 * (2 ** (attempt - 1))
                    logger.warning(
                        "Transient Gemini error on attempt %d/%d (%s); retrying in %.1fs",
                        attempt,
                        self._settings.llm_max_retries,
                        exc.__class__.__name__,
                        backoff,
                    )
                    await asyncio.sleep(backoff)
                    continue
                break

        logger.error("Gemini extraction failed: %s", last_exc.__class__.__name__)
        raise LLMExtractionError("Failed to extract invoice data from document.") from last_exc

