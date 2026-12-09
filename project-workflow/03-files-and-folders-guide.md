# 03. Every File & Folder Explained

A quick map so you always know where to look or where to add new code.

---

## Root Directory

| File / Folder | Purpose |
| :--- | :--- |
| [ROADMAP.md](file:///d:/Pravin/Projects/ai-learning-end-to-end/ROADMAP.md) | 4-week learning plan (Gen AI -> RAG -> AI Agent -> Agentic AI). |
| [PRODUCT_BLUEPRINT.md](file:///d:/Pravin/Projects/ai-learning-end-to-end/PRODUCT_BLUEPRINT.md) | Business & technical architecture of MarginGuard. |
| [BRD.md](file:///d:/Pravin/Projects/ai-learning-end-to-end/BRD.md) | Business Requirements Document (personas, KPIs, FR-1 to FR-6). |
| [WORKFLOW.md](file:///d:/Pravin/Projects/ai-learning-end-to-end/WORKFLOW.md) | High-level developer onboarding & system flow. |
| [RUNNING.md](file:///d:/Pravin/Projects/ai-learning-end-to-end/RUNNING.md) | Step-by-step commands to run Docker, Backend, Frontend, and Tests. |
| [JWT_AUTH_GUIDE.md](file:///d:/Pravin/Projects/ai-learning-end-to-end/JWT_AUTH_GUIDE.md) | Deep dive into how JWT login & route protection work. |
| [GEMINI.md](file:///d:/Pravin/Projects/ai-learning-end-to-end/GEMINI.md) | Mandatory production engineering & security rules for this repo. |
| [backend/.env.example](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/.env.example) | Template of required backend environment variables (copy to `backend/.env`). |
| [docker-compose.yml](file:///d:/Pravin/Projects/ai-learning-end-to-end/docker-compose.yml) | Starts `postgres` (`pgvector`), `backend`, and `frontend` together. |

---

## Backend (`backend/`)

| File | What It Does |
| :--- | :--- |
| [pyproject.toml](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/pyproject.toml) | Project metadata, `ruff` lint rules, and `pytest` configuration. |
| [requirements.txt](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/requirements.txt) | Flat list of Python packages for `pip install -r requirements.txt`. |
| [Dockerfile](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/Dockerfile) | Multi-stage non-root Docker build for FastAPI. |
| [main.py](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/app/main.py) | Entrypoint: initializes settings, logging, CORS, and API routers. |
| [config.py](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/app/core/config.py) | `Settings` class + `get_settings()` reading `.env`. |
| [logging.py](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/app/core/logging.py) | Formats logs as structured JSON with timestamps and `request_id`. |
| [security.py](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/app/core/security.py) | Password hashing (`bcrypt`), JWT creation/decoding, and `get_current_user`. |
| [routes_health.py](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/app/api/routes_health.py) | `/health` and `/ready` endpoints for uptime & Docker health checks. |
| [routes_auth.py](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/app/api/routes_auth.py) | `/api/v1/auth/login` (issue JWT) and `/api/v1/auth/me` (verify JWT). |
| [schemas.py](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/app/agents/schemas.py) | Pydantic models: `ExtractedInvoice`, `LineItem`, `AuditFlag`, `AuditResult`. |
| [auditor.py](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/app/agents/auditor.py) | Core money-saving checks: >2% price hike, duplicate bill, math error, GSTIN format. |
| [test_auditor.py](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/tests/unit/test_auditor.py) | Offline unit tests proving the audit math and price-hike rules work. |
| [test_auth.py](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/tests/unit/test_auth.py) | Offline unit tests for JWT login, expiration, and protected routes. |

---

## Frontend (`frontend/`) & Data (`data/`)

| File | What It Does |
| :--- | :--- |
| [App.tsx](file:///d:/Pravin/Projects/ai-learning-end-to-end/frontend/src/App.tsx) | Root React component checking `/health` and rendering the bill upload UI. |
| [main.tsx](file:///d:/Pravin/Projects/ai-learning-end-to-end/frontend/src/main.tsx) | Mounts React into `index.html`. |
| [vite.config.ts](file:///d:/Pravin/Projects/ai-learning-end-to-end/frontend/vite.config.ts) | Configures Vite dev server on port `5173`. |
| [gst_hsn_rates.json](file:///d:/Pravin/Projects/ai-learning-end-to-end/data/gst_hsn_rates.json) | Sample GST tax-slab data (Dairy, Oils, Grains, Packaging) for RAG. |
