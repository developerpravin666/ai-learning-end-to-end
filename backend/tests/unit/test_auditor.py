"""Offline unit tests for deterministic invoice audit rules."""

from datetime import date

from app.agents.auditor import run_deterministic_audit
from app.agents.schemas import AlertType, ExtractedInvoice, LineItem


def _sample_invoice(
    invoice_number: str = "INV-101",
    gstin: str = "27AABCU9603R1ZM",
    unit_price: float = 320.0,
    grand_total: float = 3360.0,
) -> ExtractedInvoice:
    return ExtractedInvoice(
        vendor_name="Fresh Dairy Suppliers",
        gstin=gstin,
        invoice_number=invoice_number,
        invoice_date=date(2026, 12, 8),
        subtotal=3200.0,
        gst_total=160.0,
        grand_total=grand_total,
        line_items=[
            LineItem(
                raw_name="Amul Paneer 1kg",
                normalized_name="paneer",
                quantity=10.0,
                unit="kg",
                unit_price=unit_price,
                gst_pct=5.0,
                line_total=3360.0,
            )
        ],
    )


def test_clean_invoice_auto_verifies() -> None:
    invoice = _sample_invoice()
    result = run_deterministic_audit(
        invoice=invoice,
        historical_rates={"paneer": [320.0, 318.0, 320.0]},
        existing_invoice_numbers={"INV-100"},
    )
    assert result.status == "AUTO_VERIFIED"
    assert result.flags == []
    assert result.potential_savings_inr == 0.0


def test_price_hike_above_threshold_flags_red() -> None:
    invoice = _sample_invoice(unit_price=340.0, grand_total=3570.0)
    result = run_deterministic_audit(
        invoice=invoice,
        historical_rates={"paneer": [320.0, 320.0, 320.0]},
        existing_invoice_numbers=set(),
    )
    assert result.status == "NEEDS_REVIEW"
    assert any(f.alert_type == AlertType.PRICE_HIKE for f in result.flags)
    assert result.potential_savings_inr == 200.0


def test_duplicate_invoice_and_math_error_flagged() -> None:
    invoice = _sample_invoice(invoice_number="INV-100", grand_total=3500.0)
    result = run_deterministic_audit(
        invoice=invoice,
        historical_rates={},
        existing_invoice_numbers={"INV-100"},
    )
    alert_types = {f.alert_type for f in result.flags}
    assert AlertType.DUPLICATE_INVOICE in alert_types
    assert AlertType.MATH_ERROR in alert_types


def test_invalid_gstin_flagged() -> None:
    invoice = _sample_invoice(gstin="BADGSTIN123")
    result = run_deterministic_audit(
        invoice=invoice,
        historical_rates={},
        existing_invoice_numbers=set(),
    )
    assert any(f.alert_type == AlertType.INVALID_GSTIN for f in result.flags)
