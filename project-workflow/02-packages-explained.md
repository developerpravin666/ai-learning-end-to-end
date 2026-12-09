# 02. Every Package Explained (With Real Use Cases)

Here is why each package in [requirements.txt](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/requirements.txt) and [package.json](file:///d:/Pravin/Projects/ai-learning-end-to-end/frontend/package.json) is in this project.

---

## Backend Packages (`backend/requirements.txt`)

| Package | Simple Meaning | Real Use Case in MarginGuard |
| :--- | :--- | :--- |
| **`fastapi`** | Modern, fast Python web framework for building APIs. | Powers `/health`, `/api/v1/auth/login`, bill upload, and SSE streaming endpoints. |
| **`uvicorn[standard]`** | High-speed ASGI web server that runs FastAPI. | Starts the Python server on port `8000` and handles multiple async requests concurrently. |
| **`pydantic`** | Data validation library using Python type hints. | Forces Gemini to return exact JSON (`ExtractedInvoice`, `LineItem`) instead of messy text. |
| **`pydantic-settings`** | Reads `.env` files into typed Python objects. | Safely loads `GEMINI_API_KEY`, `JWT_SECRET_KEY`, and `PRICE_HIKE_THRESHOLD_PCT=2.0`. |
| **`python-multipart`** | Lets FastAPI accept file uploads (`multipart/form-data`). | Needed when the store manager uploads 10–20 bill photos from React PWA. |
| **`google-genai`** | Official Google Gemini SDK. | Sends raw bill photos to `gemini-2.5-flash` to read printed & handwritten line items. |
| **`langgraph`** | Stateful multi-step AI workflow engine. | Runs the **Extract -> Audit -> RAG Tax Check -> Human Approval (HITL)** pipeline. |
| **`sqlalchemy[asyncio]`** | Async Python ORM / SQL toolkit. | Defines and queries `vendors`, `invoices`, and `audit_alerts` tables cleanly. |
| **`asyncpg`** | Ultra-fast async PostgreSQL driver. | Connects SQLAlchemy to PostgreSQL without blocking the FastAPI event loop. |
| **`pgvector`** | PostgreSQL extension & Python helper for vector embeddings. | Stores GST HSN/SAC rule embeddings so RAG can match *"Amul Paneer"* to its 5% GST rule. |
| **`pyjwt`** | Signs and verifies JSON Web Tokens (JWT). | Issues login tokens (`POST /api/v1/auth/login`) and protects dashboard routes. |
| **`bcrypt`** | Industry-standard password hashing. | Hashes passwords safely so plain-text passwords are never stored. |
| **`openpyxl`** | Reads and writes Excel (`.xlsx`) files. | Powers the **1-click Excel export** for the restaurant owner's Chartered Accountant (CA). |
| **`pytest` + `pytest-asyncio`** | Automated testing framework. | Runs fast offline unit tests (`test_auditor.py`, `test_auth.py`) in seconds. |
| **`httpx`** | Async HTTP client (also used by FastAPI `TestClient`). | Simulates real HTTP `POST`/`GET` API calls inside unit tests. |
| **`ruff`** | All-in-one fast Python linter & code formatter. | Catches bugs (like `B008`) and keeps all team code formatted identically. |

---

## Frontend Packages (`frontend/package.json`)

| Package | Simple Meaning | Real Use Case in MarginGuard |
| :--- | :--- | :--- |
| **`react` & `react-dom`** | UI component library. | Renders the mobile bill upload screen, split-screen audit review, and approval buttons. |
| **`typescript`** | JavaScript with static types. | Prevents frontend bugs by catching mismatched API response fields before runtime. |
| **`vite` + `@vitejs/plugin-react`** | Fast modern frontend build tool & dev server. | Gives instant hot-reload during development (`npm run dev`) and builds tiny production bundles. |
