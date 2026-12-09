# Developer & System Workflow Guide (`WORKFLOW.md`)

Welcome to **MarginGuard**! This guide is written so any new developer can understand **how the entire system works end-to-end** in under 10 minutes—from a store manager snapping a bill photo on React to Tally XML export.

---

## 1. The 30-Second Mental Model

MarginGuard is a **5-stage pipeline**:

```text
[1. Upload (React PWA)]
        │  multipart images
        ▼
[2. Extract (Gemini 2.5 Flash)]  ──► Gen AI: Image -> Strict Pydantic JSON
        │
        ▼
[3. Audit (Python + pgvector RAG)] ──► Deterministic Rules + GST RAG + LangGraph
        │
        ▼
[4. Human Review (HITL Pause)]    ──► Owner/CA clicks Approve / Edit / Reject
        │
        ▼
[5. Export & Act]                 ──► Tally XML / Excel + Vendor Dispute Draft
```

---

## 2. End-to-End Request & Agentic Workflow

```mermaid
flowchart LR
    subgraph Frontend ["Frontend (React + TS PWA)"]
        U1["CapturePage<br/>(Upload 1-20 Bills)"]
        U2["DashboardPage<br/>(Split View + Flags)"]
    end

    subgraph API ["FastAPI Layer (app/api/)"]
        R1["POST /invoices/upload"]
        R2["GET /invoices/stream/:batch_id (SSE)"]
        R3["POST /invoices/:id/approve"]
        R4["GET /exports/tally-xml"]
    end

    subgraph Core ["AI & Audit Pipeline (app/agents/ & app/rag/)"]
        G1["1. Gemini Extractor<br/>(app/core/llm.py)"]
        A1["2. Deterministic Auditor<br/>(app/agents/auditor.py)"]
        RAG["3. GST & Contract RAG<br/>(app/rag/retriever.py)"]
        HITL{"4. Any Flags?"}
    end

    subgraph DB ["PostgreSQL + pgvector"]
        T1[("invoices & line_items")]
        T2[("gst_knowledge_chunks")]
    end

    U1 --> R1 --> G1 --> A1
    A1 <--> T1
    A1 <--> RAG <--> T2
    A1 --> HITL
    HITL -->|"Yes -> NEEDS_REVIEW"| R2 --> U2
    HITL -->|"No -> AUTO_VERIFIED"| R2
    U2 --> R3 --> T1
    U2 --> R4 --> T1
```

---

## 3. Code Walkthrough: What Happens at Each Step?

When a bill is uploaded, follow the execution across these exact modules:

### Step 1: API Receives Images (`backend/app/api/routes_invoices.py`)
- Validates file count (1–20), MIME type (`image/jpeg`, `image/png`, `image/webp`, `application/pdf`), and max size (10 MB).
- Assigns a `batch_id` / `request_id` for structured logging and returns `202 Accepted` immediately so the mobile UI never freezes.

### Step 2: Multimodal Extraction (`backend/app/core/llm.py` + `app/agents/prompts.py`)
- Sends the raw bill image + versioned extraction prompt to **`gemini-2.5-flash`**.
- Enforces **Structured Output** using `ExtractedInvoice` (`app/agents/schemas.py` — Pydantic v2).
- Wraps the call with an explicit **timeout** and **exponential backoff retries** for transient rate limits.

### Step 3: Automated Audit Engine (`backend/app/agents/auditor.py` + `app/agents/graph.py`)
Runs 4 checks before any bill can be approved:
1. **Math Check (`check_invoice_math`):** Verifies `sum(qty * unit_price * (1 + gst_pct / 100))` matches `grand_total` within ₹1.00 tolerance.
2. **Duplicate Check (`check_duplicate_invoice`):** Queries PostgreSQL for `(vendor_gstin, invoice_number)`.
3. **Price Hike Check (`check_price_hike`):** Compares each item's `unit_price` against the vendor's last 3 approved bills. Any jump **> 2%** creates a `PRICE_HIKE` alert with the exact ₹ overcharge.
4. **GSTIN & Tax Slab Check (`validate_gstin` + `app/rag/retriever.py`):**
   - Validates 15-character GSTIN format & checksum deterministically.
   - Uses **Hybrid Search (`pgvector` cosine similarity + PostgreSQL `tsvector` full-text search)** on `gst_knowledge_chunks` to verify the billed `gst_pct` against official HSN/SAC slabs.

### Step 4: Human-in-the-Loop (HITL) Pause (`app/agents/graph.py`)
- If **any** `RED` or `AMBER` flag is raised, the LangGraph workflow pauses at `NEEDS_REVIEW`.
- The React dashboard displays the bill photo side-by-side with the flagged rows.
- The owner/CA calls `POST /api/v1/invoices/{id}/approve` (or edits a line item) to resume and commit the invoice to the approved ledger.

### Step 5: Export & Vendor Dispute (`app/services/export_service.py`)
- **Tally XML / Excel:** Converts all `APPROVED` invoices in a date range into Tally Prime Purchase Vouchers (`.xml`) or `.xlsx`.
- **Dispute Draft:** If requested, an agent drafts a polite WhatsApp/Email message citing the exact invoice number, previous rate, and new rate—never auto-sent without user confirmation.

---

## 4. Folder Map for New Developers

| Path | Responsibility |
| :--- | :--- |
| `backend/app/api/` | FastAPI HTTP/SSE routes only (no business logic) |
| `backend/app/core/` | Settings (`config.py`), JSON logging (`logging.py`), Gemini client (`llm.py`) |
| `backend/app/agents/` | Pydantic schemas, prompts, deterministic auditor, tools, LangGraph workflow |
| `backend/app/rag/` | GST/contract chunk ingestion & `pgvector` hybrid retriever |
| `backend/app/db/` | Async SQLAlchemy / `asyncpg` models and DB session |
| `backend/app/services/` | Business orchestration (`invoice_service.py`, `export_service.py`) |
| `backend/tests/unit/` | Fast offline `pytest` suite (mocked LLM, deterministic audit tests) |
| `frontend/src/` | React + TypeScript + Vite PWA (`CapturePage`, `DashboardPage`, `VendorsPage`) |
| `data/` | Sample bill images & seed `gst_hsn_rates.json` |

---

## 5. Quick Start for Local Development

### Option A: Docker Compose (Recommended)
```bash
cp .env.example .env
# Add your GEMINI_API_KEY in .env
docker compose up --build
```
- **Frontend (React):** `http://localhost:5173`
- **Backend (FastAPI Docs):** `http://localhost:8000/docs`
- **Health Check:** `http://localhost:8000/health`

### Option B: Run Backend Locally + Run Tests
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Mac/Linux: source .venv/bin/activate
pip install -e ".[dev]"
pytest tests/unit -v
ruff check .
uvicorn app.main:app --reload
```
