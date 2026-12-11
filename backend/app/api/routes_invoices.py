"""Invoice upload and multimodal extraction API routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.agents.schemas import ExtractedInvoice
from app.core.config import Settings, get_settings
from app.core.llm import GeminiInvoiceExtractor, LLMExtractionError
from app.core.security import TokenPayload, get_current_user

router = APIRouter(prefix="/api/v1/invoices", tags=["invoices"])

ALLOWED_MIME_TYPES: frozenset[str] = frozenset(
    {
        "image/jpeg",
        "image/png",
        "image/webp",
        "application/pdf",
    }
)


def get_invoice_extractor(
    settings: Annotated[Settings, Depends(get_settings)],
) -> GeminiInvoiceExtractor:
    """Dependency providing the Gemini multimodal invoice extractor."""
    return GeminiInvoiceExtractor(settings=settings)


@router.post("/extract", response_model=ExtractedInvoice)
async def extract_invoice_from_file(
    file: Annotated[UploadFile, File(...)],
    current_user: Annotated[TokenPayload, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
    extractor: Annotated[GeminiInvoiceExtractor, Depends(get_invoice_extractor)],
) -> ExtractedInvoice:
    """Extract structured invoice JSON from an uploaded bill image or PDF."""
    _ = current_user
    mime_type = (file.content_type or "").lower()
    if mime_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Allowed: JPEG, PNG, WEBP, PDF.",
        )

    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {settings.max_upload_mb} MB.",
        )

    try:
        return await extractor.extract_invoice(file_bytes=raw_bytes, mime_type=mime_type)
    except LLMExtractionError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to extract invoice details from the uploaded document.",
        ) from exc

