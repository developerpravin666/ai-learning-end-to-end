"""Pydantic v2 schemas for multimodal invoice extraction and automated auditing."""

from datetime import date
from enum import StrEnum

from pydantic import BaseModel, Field


class AlertSeverity(StrEnum):
    """Severity level for an audit finding."""

    RED = "RED"
    AMBER = "AMBER"


class AlertType(StrEnum):
    """Supported audit check categories."""

    PRICE_HIKE = "PRICE_HIKE"
    DUPLICATE_INVOICE = "DUPLICATE_INVOICE"
    MATH_ERROR = "MATH_ERROR"
    INVALID_GSTIN = "INVALID_GSTIN"
    GST_MISMATCH = "GST_MISMATCH"


class LineItem(BaseModel):
    """Single extracted line item from a vendor bill."""

    raw_name: str = Field(..., min_length=1)
    normalized_name: str = Field(..., min_length=1)
    quantity: float = Field(..., gt=0)
    unit: str = Field(default="unit", min_length=1)
    unit_price: float = Field(..., ge=0)
    gst_pct: float = Field(default=0.0, ge=0, le=28)
    line_total: float = Field(..., ge=0)


class ExtractedInvoice(BaseModel):
    """Structured output schema enforced on Gemini multimodal extraction."""

    vendor_name: str = Field(..., min_length=1)
    gstin: str | None = Field(default=None)
    invoice_number: str = Field(..., min_length=1)
    invoice_date: date
    subtotal: float = Field(..., ge=0)
    gst_total: float = Field(..., ge=0)
    grand_total: float = Field(..., ge=0)
    line_items: list[LineItem] = Field(..., min_length=1)


class AuditFlag(BaseModel):
    """Single flagged anomaly detected during invoice audit."""

    alert_type: AlertType
    severity: AlertSeverity
    item_name: str | None = None
    expected_value: str
    actual_value: str
    overcharge_inr: float = 0.0
    message: str


class AuditResult(BaseModel):
    """Aggregated audit outcome for one invoice."""

    invoice_number: str
    status: str  # AUTO_VERIFIED | NEEDS_REVIEW
    potential_savings_inr: float = 0.0
    flags: list[AuditFlag] = Field(default_factory=list)
