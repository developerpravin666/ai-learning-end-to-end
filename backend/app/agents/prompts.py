"""Versioned prompt templates for multimodal extraction and vendor dispute drafting."""

INVOICE_EXTRACTION_PROMPT_VERSION = "v1.0"

INVOICE_EXTRACTION_PROMPT = """
You are an expert Indian retail & restaurant accounting assistant.
Extract all invoice details accurately from the attached vendor bill image or PDF.

Rules:
1. Extract vendor_name, gstin (15-char Indian GSTIN if visible, else null),
   invoice_number, invoice_date (YYYY-MM-DD), subtotal, gst_total, and grand_total.
2. Extract every line_item with:
   - raw_name: exact text on the bill
   - normalized_name: lowercase generic item name (e.g., "Amul Paneer 1kg" -> "paneer")
   - quantity: numeric quantity (> 0)
   - unit: normalized unit (kg, g, l, ml, pcs, box, unit)
   - unit_price: rate per unit before GST
   - gst_pct: GST percentage (0, 5, 12, 18, or 28; 0 if not shown)
   - line_total: total amount for that line
3. Never invent missing numbers; if a field is unreadable, use 0.0 for optional tax
   and preserve exact printed totals.
""".strip()

DISPUTE_DRAFT_PROMPT_VERSION = "v1.0"

DISPUTE_DRAFT_PROMPT = """
Draft a polite, professional WhatsApp/Email message to the vendor regarding
the flagged invoice discrepancies below. Include the invoice number, item name,
previous rate, billed rate, and total overcharge in INR. Keep it concise.
""".strip()

