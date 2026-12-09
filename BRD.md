# Business Requirements Document (BRD): MarginGuard

**Project Name:** MarginGuard — AI Vendor Bill Audit & Leak Prevention Copilot  
**Version:** 1.0 (MVP)  
**Target Audience:** Restaurant chains, cloud kitchens, retail stores, Chartered Accountants (CAs), and engineering teams.

---

## 1. Executive Summary

Restaurant and retail businesses lose **3% to 7% of their net profit** every month due to silent vendor price creep, duplicate invoices, manual calculation mistakes, and incorrect GST tax slabs. Because store managers handle 20–50 paper or handwritten bills daily, manual line-by-line verification against historical rates rarely happens.

**MarginGuard** is an AI-powered web & mobile (React PWA) application that lets store managers snap photos of vendor bills at closing time. Using **Gemini 2.5 Flash** for multimodal extraction, **PostgreSQL (`pgvector`)** for historical rate & GST rule retrieval (RAG), and a **LangGraph** audit workflow with Human-in-the-Loop (HITL) approval, MarginGuard automatically flags overcharges and exports clean, CA-ready **Tally XML / Excel** files.

---

## 2. Problem Statement

| Pain Point | Real-World Impact |
| :--- | :--- |
| **Silent Vendor Price Creep** | Suppliers raise unit rates (e.g., Paneer +₹20/kg, Cooking Oil +₹15/L) without notice; managers pay without comparing against last week's bill. |
| **Manual Math & Duplicate Errors** | Handwritten or thermal bills contain `Qty × Rate + GST ≠ Total` mistakes or repeated invoice numbers. |
| **Wrong GST Slabs** | Vendors charge 18% GST on 5% food items or use invalid GSTINs, causing ITC (Input Tax Credit) loss during CA filing. |
| **Slow Tally / Accounting Entry** | Accountants spend hours manually typing paper bills into Tally or Petpooja. |

---

## 3. User Personas

1. **Store Manager (Mobile / PWA User)**
   - **Goal:** Upload 10–20 paper/handwritten bill photos in under 2 minutes at closing time.
   - **Needs:** Zero friction mobile camera upload, instant upload confirmation, no complex forms.
2. **Business Owner / Operations Lead (Dashboard User)**
   - **Goal:** Catch overcharges before paying vendors and see monthly money saved.
   - **Needs:** Clear red/amber/green flags, side-by-side bill photo vs. extracted numbers, 1-click Approve/Reject/Dispute.
3. **Chartered Accountant / Finance Team (Export User)**
   - **Goal:** Receive clean, GST-validated purchase data ready for Tally/accounting.
   - **Needs:** 1-click Tally XML and Excel (`.xlsx`) export with zero duplicate entries.

---

## 4. Business Objectives & Success Metrics (KPIs)

| Metric | Target (MVP) |
| :--- | :--- |
| **Line-Item Extraction Accuracy** | ≥ 95% on printed bills; ≥ 85% on clear handwritten bills |
| **Processing Time per Bill** | < 5 seconds from image upload to audit result |
| **Price Hike Detection** | 100% deterministic flagging for rate increases > 2% |
| **Time Saved on Accounting** | ≥ 70% reduction in manual Tally data-entry time |
| **ROI for Customer** | Identify ≥ ₹15,000–₹30,000/month in preventable leaks per outlet |

---

## 5. Functional Requirements

### FR-1: Mobile-Friendly Bill Capture (React PWA)
- **FR-1.1:** Users can capture photos via mobile camera or drag-and-drop 1–20 bill images (`JPEG`, `PNG`, `WEBP`, `PDF`) in one batch.
- **FR-1.2:** System validates file size (max 10 MB/file) and MIME type before upload.
- **FR-1.3:** Real-time upload and processing progress streamed to UI via Server-Sent Events (SSE).

### FR-2: Multimodal Bill Extraction (Gen AI)
- **FR-2.1:** Send raw bill images to `gemini-2.5-flash` with strict Pydantic JSON schema enforcement.
- **FR-2.2:** Extract header fields: `vendor_name`, `gstin`, `invoice_number`, `invoice_date`, `subtotal`, `gst_total`, `grand_total`.
- **FR-2.3:** Extract every line item: `raw_name`, `normalized_name`, `quantity`, `unit`, `unit_price`, `gst_pct`, `line_total`.

### FR-3: Automated "Money-Saving" Audit Engine
- **FR-3.1 (Price Hike Alert):** Compare each item's `unit_price` against the vendor's last 3 approved bills. Flag increases **> 2.0%** as `RED` (`PRICE_HIKE`).
- **FR-3.2 (Duplicate Bill Check):** Check `(vendor_gstin/vendor_id, invoice_number)` in PostgreSQL. Flag matches as `RED` (`DUPLICATE_INVOICE`).
- **FR-3.3 (Math Verification):** Verify `sum(qty * unit_price * (1 + gst_pct/100))` matches `grand_total` within ₹1.00 rounding tolerance. Flag mismatches as `RED` (`MATH_ERROR`).
- **FR-3.4 (GSTIN & Tax Slab Validation):** Validate 15-character GSTIN format & checksum. Use **RAG (`pgvector` + `tsvector`)** over GST HSN/SAC rules to flag mismatched tax slabs (`GST_MISMATCH`).

### FR-4: Human-in-the-Loop (HITL) Review Dashboard
- **FR-4.1:** Bills with zero flags enter `AUTO_VERIFIED` (still reviewable); bills with any flag pause at `NEEDS_REVIEW`.
- **FR-4.2:** Split-screen UI shows original bill image alongside editable extracted line items and red-flag explanations.
- **FR-4.3:** Owner/CA must explicitly **Approve** or **Reject** flagged bills before they enter the exportable ledger.

### FR-5: One-Click Tally XML & Excel Export
- **FR-5.1:** Filter approved bills by date range and outlet.
- **FR-5.2:** Generate valid **Tally Prime XML** (Purchase Vouchers) and **Excel (`.xlsx`)** summary + line-item sheets.

### FR-6: Vendor Dispute Draft (Agentic Action)
- **FR-6.1:** For approved `PRICE_HIKE` flags, an AI agent drafts a polite WhatsApp/Email message citing the invoice number, item, old rate, new rate, and ₹ overcharge.
- **FR-6.2:** Message is **never** sent automatically; user must review and click Copy/Send.

---

## 6. Non-Functional Requirements

- **Performance:** Async FastAPI I/O; batch upload returns `202 Accepted` immediately while processing streams via SSE.
- **Security & Privacy:** Parameterized SQL only; PII (phone/email) redacted in logs; no raw stack traces exposed in API errors; `.env` secrets never committed.
- **Reliability:** Bounded LLM retries with exponential backoff and explicit timeouts; deterministic fallback if Gemini rate-limits.
- **Observability:** Structured JSON logs with `request_id` / `batch_id`, plus token usage and latency tracking per bill.
- **Testability:** 100% offline unit tests for audit math, GSTIN, and price-hike rules; Golden Dataset of sample bills for extraction evaluation.

---

## 7. Out of Scope for MVP (v1)

- Direct two-way WhatsApp Business API webhook integration (v1 uses React PWA upload + copy/share dispute text).
- Automated bank payment / UPI settlement.
- Multi-currency international tax rules (v1 targets Indian GST).
