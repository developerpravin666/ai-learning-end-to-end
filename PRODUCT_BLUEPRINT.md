# Product Blueprint: MarginGuard — AI Vendor Bill Audit & Leak Prevention for Restaurants & Retail

> **Mission:** Stop restaurant and retail owners from losing **3%–7% of net profit** to silent vendor price creep, duplicate bills, math errors, and wrong GST slabs—using **React PWA + FastAPI + PostgreSQL (`pgvector`) + Gemini (`gemini-2.5-flash`) + LangGraph**.

---

## 1. Product & Commercial Overview

- **Target Buyers:** Independent restaurants, cloud kitchens, café chains, supermarkets, and retail stores (1–20 outlets) + their Chartered Accountants (CAs).
- **The Pain:** Store managers receive 20–50 paper/handwritten bills daily. Nobody has time to cross-check today's rate of cooking oil or paneer against last week's bill, verify `Qty × Rate + GST = Total`, or catch duplicate invoice numbers.
- **The ROI Pitch:** *"If your monthly vendor spend is ₹10,00,000, saving even 3% puts ₹30,000/month back in your pocket. Our tool costs ₹1,499/month."*

---

## 2. How This Product Covers All 4 AI Layers

This single product lets you learn **Gen AI -> RAG -> AI Agent -> Agentic AI** in a real commercial workflow:

| Layer | Where It Lives in MarginGuard |
| :--- | :--- |
| **1. Gen AI (Multimodal + Structured Output)** | `gemini-2.5-flash` reads raw phone photos (printed or handwritten bills) and outputs strict **Pydantic JSON** (Vendor, GSTIN, Invoice #, Date, Line Items). |
| **2. RAG (PostgreSQL `pgvector` + `tsvector`)** | Indexes **GST HSN/SAC tax-slab schedules** and **vendor rate contracts** so the system verifies whether an item (e.g., Paneer vs. Packaged Butter) is billed at the right GST % with citations. |
| **3. AI Agent (Tools + Memory)** | An agent uses typed tools: `get_item_price_history`, `check_duplicate_invoice`, `validate_gstin_format`, and `search_gst_rules` (RAG) to investigate flagged anomalies. |
| **4. Agentic AI (LangGraph + HITL)** | Multi-step workflow: **Extractor → Deterministic Auditor → RAG Tax/Contract Verifier → Dispute Drafter**, pausing for **Human-in-the-Loop (HITL)** owner/CA approval before exporting to Tally/Petpooja or sending a vendor dispute message. |

---

## 3. Business Flow (End-to-End)

```mermaid
flowchart TD
    A["1. Store Manager at Closing Time<br/>Snaps 10-20 bill photos on React PWA"] --> B["2. Upload & Queue<br/>Images stored; FastAPI triggers async pipeline"]
    B --> C["3. Gemini 2.5 Flash Extraction<br/>Multimodal -> Strict JSON Invoice Schema"]
    C --> D["4. Automated Audit Engine<br/>Price Hike >2% | Duplicate Bill | Math Error | GST Slab"]
    D -->|"All Checks Green"| E["Auto-Verified Queue"]
    D -->|"Red / Amber Flags"| F["Flagged Review Queue<br/>(HITL Pause)"]
    E --> G["5. Owner / CA Dashboard (React)<br/>Review flags, Approve / Reject / Edit"]
    F --> G
    G -->|"Approved"| H["6a. One-Click Export<br/>Tally XML / Excel / Petpooja"]
    G -->|"Dispute Vendor"| H2["6b. Agent Drafts WhatsApp/Email<br/>Rate-hike proof sent after HITL approval"]
```

### Step-by-Step Business Workflow
1. **Capture (Store Manager):** At closing time, manager opens the mobile-friendly **React PWA**, snaps/drops 10–20 bill photos (or forwards from WhatsApp).
2. **Extract (Gen AI):** Backend sends each image to `gemini-2.5-flash` with a strict Pydantic JSON schema to extract `vendor_name`, `gstin`, `invoice_number`, `invoice_date`, and all `line_items`.
3. **Audit (Deterministic + RAG + Agent):**
   - **Price Hike Check:** Normalize item name (e.g., *"Amul Paneer 1kg"* / *"Paneer"*) and compare unit rate against the vendor's last 3 bills in PostgreSQL. Flag **> 2% increase** in red.
   - **Duplicate & Math Check:** Check `(vendor_id, invoice_number)` uniqueness; verify `sum(qty * rate * (1 + gst_pct/100)) == invoice_total` (within ₹1 rounding tolerance).
   - **GSTIN & Tax Slab Check:** Validate 15-character GSTIN regex + checksum; query RAG (`pgvector` GST HSN table) to flag wrong GST slabs (e.g., 18% charged on a 5% item).
4. **Review & Approve (Owner / CA in React):** Dashboard shows clean green bills vs. red-flagged bills side-by-side with the original bill photo, historical price chart, and exact ₹ overcharged. Owner clicks **Approve**, **Edit**, or **Flag for Vendor Dispute**.
5. **Export & Action:**
   - **Accounting:** 1-click download of **Tally XML** or **Excel (`.xlsx`)** / Petpooja-compatible CSV.
   - **Vendor Recovery:** Optional HITL-approved WhatsApp/Email summary sent to the supplier showing the exact rate difference.

---

## 4. Technical Architecture Flow

```mermaid
sequenceDiagram
    participant UI as React PWA (Vite + TS)
    participant API as FastAPI Backend
    participant Gem as Gemini 2.5 Flash
    participant LG as LangGraph Audit Agent
    participant DB as PostgreSQL + pgvector

    UI->>API: POST /api/v1/invoices/upload (multipart images)
    API->>DB: Save raw image metadata (status=PROCESSING)
    API-->>UI: 202 Accepted (job_id / SSE stream URL)

    API->>Gem: Multimodal image + Pydantic InvoiceSchema
    Gem-->>API: Structured JSON (vendor, gstin, line_items)

    API->>LG: Start Audit Graph (invoice_json, outlet_id)
    LG->>DB: Query last 3 rates & duplicate invoice_no
    LG->>DB: Hybrid Search (pgvector + tsvector) on GST HSN & contracts
    LG-->>API: AuditResult (flags, savings_rs, status=NEEDS_REVIEW)

    API-->>UI: SSE event: invoice_ready + flags
    UI->>API: POST /api/v1/invoices/{id}/approve (HITL decision)
    API->>DB: Persist approved invoice & ledger entries
    UI->>API: GET /api/v1/exports/tally-xml?from=...&to=...
    API-->>UI: Download Tally XML / Excel
```

---

## 5. Production Project Code Structure

Aligned with [GEMINI.md](file:///d:/Pravin/Projects/ai-learning-end-to-end/GEMINI.md) (strict separation of concerns, Pydantic v2, async FastAPI, React + TypeScript):

```text
marginguard/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── routes_health.py      # /health, /ready (DB check)
│   │   │   ├── routes_invoices.py    # Upload, list, SSE status, approve/reject
│   │   │   ├── routes_vendors.py     # Vendor list, price history trends
│   │   │   └── routes_exports.py     # Tally XML & Excel (.xlsx) export
│   │   ├── core/
│   │   │   ├── config.py             # pydantic-settings (GEMINI_API_KEY, DATABASE_URL, thresholds)
│   │   │   ├── logging.py            # Structured JSON logging + request_id
│   │   │   ├── llm.py                # Async Gemini client (timeouts, retries, token/cost logging)
│   │   │   └── security.py           # File size/type validation, PII redaction
│   │   ├── rag/
│   │   │   ├── ingest_gst.py         # Idempotent ingestion of GST HSN/SAC rules & contracts
│   │   │   └── retriever.py          # pgvector + tsvector hybrid search (RRF)
│   │   ├── agents/
│   │   │   ├── schemas.py            # Pydantic models: ExtractedInvoice, AuditFlag, LineItem
│   │   │   ├── prompts.py            # Versioned multimodal extraction & dispute prompts
│   │   │   ├── auditor.py            # Deterministic checks (math, GSTIN checksum, >2% hike)
│   │   │   ├── tools.py              # Typed tools (price_history, duplicate_check, gst_rag)
│   │   │   └── graph.py              # LangGraph workflow with HITL interrupt & max_steps
│   │   ├── services/
│   │   │   ├── invoice_service.py    # Orchestrates upload -> extract -> audit -> save
│   │   │   └── export_service.py     # Generates Tally XML & formatted Excel
│   │   ├── db/
│   │   │   ├── session.py            # Async SQLAlchemy / asyncpg pool
│   │   │   └── models.py             # ORM + pgvector models
│   │   └── main.py                   # FastAPI app entrypoint
│   ├── tests/
│   │   ├── unit/                     # Mocked Gemini, math/GSTIN/price-hike rule tests
│   │   ├── integration/              # FastAPI + PostgreSQL/pgvector tests
│   │   └── evals/                    # Golden dataset of sample bill images -> JSON accuracy
│   └── pyproject.toml
├── frontend/                         # React + Vite + TypeScript + Tailwind + PWA
│   ├── src/
│   │   ├── api/                      # Typed API client + SSE hook
│   │   ├── components/
│   │   │   ├── BillUploader.tsx      # Mobile camera / multi-photo dropzone
│   │   │   ├── AuditReviewCard.tsx   # Split view: Bill photo + Extracted table + Red flags
│   │   │   ├── PriceTrendChart.tsx   # Vendor rate creep chart per item
│   │   │   └── ExportModal.tsx       # 1-click Tally XML / Excel download
│   │   ├── pages/
│   │   │   ├── CapturePage.tsx       # Store manager mobile upload view
│   │   │   ├── DashboardPage.tsx     # Owner/CA review & savings summary
│   │   │   └── VendorsPage.tsx       # Vendor rate history & disputes
│   │   └── App.tsx
│   ├── package.json
│   └── vite.config.ts                # PWA manifest & service worker
├── data/
│   ├── sample_bills/                 # Test receipt images (printed & handwritten)
│   └── gst_hsn_rates.json            # Seed GST tax-slab reference data
├── docker-compose.yml                # FastAPI + React (Nginx) + PostgreSQL (pgvector)
├── Dockerfile
└── .env.example
```

---

## 6. Core PostgreSQL (`pgvector`) Data Model

| Table | Purpose | Key Columns |
| :--- | :--- | :--- |
| `vendors` | Normalized suppliers | `id`, `name`, `gstin` (unique), `phone`, `category` |
| `invoices` | Bill header & audit status | `id`, `vendor_id`, `invoice_number`, `invoice_date`, `subtotal`, `gst_total`, `grand_total`, `image_url`, `status` (`PROCESSING`, `NEEDS_REVIEW`, `APPROVED`, `REJECTED`), `potential_savings` |
| `invoice_line_items` | Per-item rates for price-creep tracking | `id`, `invoice_id`, `raw_name`, `normalized_name`, `qty`, `unit`, `unit_price`, `gst_pct`, `line_total`, `created_at` |
| `audit_alerts` | Detailed red/amber flags | `id`, `invoice_id`, `line_item_id`, `alert_type` (`PRICE_HIKE`, `DUPLICATE`, `MATH_ERROR`, `GST_MISMATCH`), `severity`, `expected_value`, `actual_value`, `message`, `resolved` |
| `gst_knowledge_chunks` | RAG store for GST slabs & vendor contracts | `id`, `source`, `hsn_code`, `content`, `embedding vector(768)`, `tsv tsvector` |

---

## 7. Key API Endpoints

- `POST /api/v1/invoices/upload` — Accepts 1–20 bill images, validates size/MIME type, starts async extraction + audit.
- `GET /api/v1/invoices/stream/{batch_id}` — SSE stream pushing real-time extraction & flag updates to React.
- `GET /api/v1/invoices?status=NEEDS_REVIEW` — Paginated list of bills with alerts and savings impact.
- `POST /api/v1/invoices/{id}/approve` — HITL endpoint: owner/CA approves (with optional line-item edits) or rejects.
- `POST /api/v1/invoices/{id}/dispute-draft` — Agent generates a polite WhatsApp/Email dispute message with historical bill proof (requires explicit send confirmation).
- `GET /api/v1/exports/tally-xml` & `GET /api/v1/exports/excel` — Downloads approved bills in Tally-ready XML or `.xlsx`.

---

## 8. Testing, Evaluation & Deployment

1. **Deterministic Unit Tests (`tests/unit/`):**
   - Test `Qty × Rate + GST ≠ Total` edge cases (rounding, discounts, missing fields).
   - Test `> 2%` price hike detection across last 3 bills (and handle unit changes like `1 kg` vs `500 g`).
   - Test 15-char GSTIN regex + checksum validation and duplicate `(vendor_id, invoice_number)` detection.
   - Mock `gemini-2.5-flash` responses so unit tests run offline in `< 2s`.
2. **AI Extraction Evals (`tests/evals/`):**
   - Build a **Golden Dataset** of 20 real bill photos (crumpled, low-light, handwritten, thermal paper) with ground-truth JSON.
   - Measure **Field Accuracy** (Invoice #, GSTIN, Total) and **Line-Item F1** before shipping prompt/model changes.
3. **Deployment:**
   - Local: `docker compose up` (FastAPI + React + PostgreSQL `pgvector`).
   - Cloud: Deploy **FastAPI** on `Google Cloud Run` or `Railway`, **PostgreSQL + pgvector** on `Supabase` / `Neon` / `Cloud SQL`, and **React PWA** on `Vercel` or `Cloudflare Pages`.
