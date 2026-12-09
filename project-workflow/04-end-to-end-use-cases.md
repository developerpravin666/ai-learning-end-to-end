# 04. End-to-End Real-World Use Cases

These three scenarios show how business problems map directly to the code you are building.

---

## Use Case 1: Store Manager Logs In at Closing Time
- **Scenario:** At 11:00 PM, the restaurant manager opens the React PWA on their phone to upload 15 paper vendor bills.
- **Code Flow:**
  1. Manager submits email + password -> React calls `POST /api/v1/auth/login` ([routes_auth.py](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/app/api/routes_auth.py)).
  2. `verify_password()` ([security.py](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/app/core/security.py)) checks the `bcrypt` hash.
  3. `create_access_token()` returns a signed JWT (`role: "store_manager"`).
  4. All subsequent upload requests carry `Authorization: Bearer <token>`.

---

## Use Case 2: Catching a Silent ₹20/kg Paneer Price Hike & Math Error
- **Scenario:** Fresh Dairy Suppliers quietly raised `Amul Paneer 1kg` from `₹320/kg` (last 3 bills) to `₹340/kg` (+6.25%) and made a ₹140 addition error on the grand total.
- **Code Flow:**
  1. `gemini-2.5-flash` extracts the photo into `ExtractedInvoice` ([schemas.py](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/app/agents/schemas.py)).
  2. `run_deterministic_audit()` ([auditor.py](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/app/agents/auditor.py)) runs:
     - `check_price_hikes()` sees `340` vs baseline `320` -> **6.25% > 2.0% threshold** -> adds `RED` `PRICE_HIKE` flag (`overcharge_inr = ₹200.00` for 10 kg).
     - `check_invoice_math()` compares `sum(qty * rate * (1 + gst/100))` vs `grand_total` -> adds `RED` `MATH_ERROR` flag.
  3. Because `flags` is non-empty, `AuditResult.status` becomes `NEEDS_REVIEW` (pauses for Human-in-the-Loop review).

---

## Use Case 3: Catching Wrong GST Slabs & Exporting to Tally
- **Scenario:** A packaging or dairy vendor bills 18% GST on a 5% item, or sends the same invoice number `INV-100` twice in the same week.
- **Code Flow:**
  1. `check_duplicate_invoice()` ([auditor.py](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/app/agents/auditor.py)) flags `INV-100` as `DUPLICATE_INVOICE`.
  2. `validate_gstin()` verifies the 15-character GSTIN format, while the RAG retriever queries [gst_hsn_rates.json](file:///d:/Pravin/Projects/ai-learning-end-to-end/data/gst_hsn_rates.json) stored in `PostgreSQL (pgvector)` to verify the GST slab.
  3. On the React dashboard, the Owner/CA reviews the red flags, clicks **Approve** (or edits the line item), and downloads the clean **Tally XML / Excel** file.
