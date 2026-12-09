"""Deterministic audit checks for vendor invoices (math, price hike, duplicate, GSTIN)."""

import re

from app.agents.schemas import AlertSeverity, AlertType, AuditFlag, AuditResult, ExtractedInvoice

GSTIN_PATTERN = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$")


def validate_gstin(gstin: str | None) -> AuditFlag | None:
    """Validate Indian 15-character GSTIN format when provided."""
    if gstin is None or not gstin.strip():
        return None

    cleaned = gstin.strip().upper()
    if not GSTIN_PATTERN.match(cleaned):
        return AuditFlag(
            alert_type=AlertType.INVALID_GSTIN,
            severity=AlertSeverity.AMBER,
            expected_value="15-char valid GSTIN",
            actual_value=cleaned,
            message=f"GSTIN '{cleaned}' does not match standard 15-character format.",
        )
    return None


def check_invoice_math(
    invoice: ExtractedInvoice,
    tolerance_inr: float = 1.0,
) -> AuditFlag | None:
    """Verify sum of line items (with GST) matches grand_total within rounding tolerance."""
    computed_total = sum(
        item.quantity * item.unit_price * (1.0 + item.gst_pct / 100.0)
        for item in invoice.line_items
    )
    diff = invoice.grand_total - computed_total
    if abs(diff) > tolerance_inr:
        return AuditFlag(
            alert_type=AlertType.MATH_ERROR,
            severity=AlertSeverity.RED,
            expected_value=f"₹{computed_total:.2f}",
            actual_value=f"₹{invoice.grand_total:.2f}",
            overcharge_inr=max(0.0, round(diff, 2)),
            message=(
                f"Invoice total ₹{invoice.grand_total:.2f} differs from computed "
                f"₹{computed_total:.2f} by ₹{abs(diff):.2f}."
            ),
        )
    return None


def check_duplicate_invoice(
    invoice_number: str,
    existing_invoice_numbers: set[str],
) -> AuditFlag | None:
    """Flag repeated invoice numbers for the same vendor."""
    normalized = invoice_number.strip().upper()
    existing_normalized = {num.strip().upper() for num in existing_invoice_numbers}
    if normalized in existing_normalized:
        return AuditFlag(
            alert_type=AlertType.DUPLICATE_INVOICE,
            severity=AlertSeverity.RED,
            expected_value="Unique invoice number",
            actual_value=invoice_number,
            message=f"Duplicate invoice number '{invoice_number}' already exists for this vendor.",
        )
    return None


def check_price_hikes(
    invoice: ExtractedInvoice,
    historical_rates: dict[str, list[float]],
    threshold_pct: float = 2.0,
) -> list[AuditFlag]:
    """Compare each line item's unit price against the average of the last 3 bills."""
    flags: list[AuditFlag] = []
    for item in invoice.line_items:
        key = item.normalized_name.strip().lower()
        recent = historical_rates.get(key, [])[:3]
        if not recent:
            continue

        baseline = sum(recent) / len(recent)
        if baseline <= 0:
            continue

        pct_jump = ((item.unit_price - baseline) / baseline) * 100.0
        if pct_jump > threshold_pct:
            overcharge = round((item.unit_price - baseline) * item.quantity, 2)
            flags.append(
                AuditFlag(
                    alert_type=AlertType.PRICE_HIKE,
                    severity=AlertSeverity.RED,
                    item_name=item.raw_name,
                    expected_value=f"₹{baseline:.2f}/{item.unit}",
                    actual_value=f"₹{item.unit_price:.2f}/{item.unit}",
                    overcharge_inr=max(0.0, overcharge),
                    message=(
                        f"{item.raw_name} jumped {pct_jump:.1f}% "
                        f"(₹{baseline:.2f} -> ₹{item.unit_price:.2f})."
                    ),
                )
            )
    return flags


def run_deterministic_audit(
    invoice: ExtractedInvoice,
    historical_rates: dict[str, list[float]],
    existing_invoice_numbers: set[str],
    price_hike_threshold_pct: float = 2.0,
    math_tolerance_inr: float = 1.0,
) -> AuditResult:
    """Run all deterministic audit checks and return an AuditResult."""
    flags: list[AuditFlag] = []

    for maybe_flag in (
        validate_gstin(invoice.gstin),
        check_invoice_math(invoice, tolerance_inr=math_tolerance_inr),
        check_duplicate_invoice(invoice.invoice_number, existing_invoice_numbers),
    ):
        if maybe_flag is not None:
            flags.append(maybe_flag)

    flags.extend(
        check_price_hikes(
            invoice,
            historical_rates=historical_rates,
            threshold_pct=price_hike_threshold_pct,
        )
    )

    savings = round(sum(flag.overcharge_inr for flag in flags), 2)
    status = "NEEDS_REVIEW" if flags else "AUTO_VERIFIED"
    return AuditResult(
        invoice_number=invoice.invoice_number,
        status=status,
        potential_savings_inr=savings,
        flags=flags,
    )
