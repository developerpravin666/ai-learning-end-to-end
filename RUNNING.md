# How to Run MarginGuard (Frontend & Backend)

This guide covers running the **React (Vite + TypeScript)** frontend, **FastAPI** backend, and **PostgreSQL (`pgvector`)** database locally or with Docker.

---

## 1. Prerequisites

- **Python:** 3.11+
- **Node.js:** 20+ (includes `npm`)
- **Docker & Docker Compose:** For `PostgreSQL (pgvector)` or full-stack container runs
- **Gemini API Key:** From Google AI Studio

---

## 2. Environment Setup

From the `backend/` folder (`ai-learning-end-to-end/backend/`):

**Windows (PowerShell):**
```powershell
Copy-Item backend\.env.example backend\.env
```

**Mac / Linux:**
```bash
cp backend/.env.example backend/.env
```

Open `backend/.env` and add your `GEMINI_API_KEY` and `JWT_SECRET_KEY`.

---

## 3. Option A: Run Everything with Docker Compose (Fastest)

```bash
docker compose up --build
```

Once started:
- **Frontend (React PWA):** http://localhost:5173
- **Backend API Docs (Swagger):** http://localhost:8000/docs
- **Backend Health Check:** http://localhost:8000/health
- **PostgreSQL (`pgvector`):** `localhost:5432`

To stop all services:
```bash
docker compose down
```

---

## 4. Option B: Run Locally (Separate Terminals for Active Development)

### Terminal 1 — Start PostgreSQL (`pgvector`)
```bash
docker compose up -d postgres
```

### Terminal 2 — Run Backend (`FastAPI`)

**Windows (PowerShell):**
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Mac / Linux:**
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Verify backend is running: open http://localhost:8000/health (should return `{"status":"ok","service":"marginguard-api"}`).

### Terminal 3 — Run Frontend (`React + Vite`)
```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 — it should show **Backend API status: ok**.

---

## 5. Running Tests & Code Checks

### Backend Unit Tests & Linting
Run from `backend/` with `.venv` activated:
```bash
pytest tests/unit -v
ruff check .
ruff format --check .
```

### Frontend Typecheck & Production Build
Run from `frontend/`:
```bash
npm run build
```

---

## 6. Troubleshooting

| Issue | Fix |
| :--- | :--- |
| `No module named pytest` | Activate `backend/.venv` first (`.\.venv\Scripts\Activate.ps1`), then run `pip install -e ".[dev]"`. |
| Frontend shows `Backend API status: offline` | Ensure FastAPI is running on port `8000` and `VITE_API_BASE_URL` in `.env` is `http://localhost:8000`. |
| Port `5432`, `8000`, or `5173` already in use | Stop the conflicting local service or change the host port mapping in `docker-compose.yml`. |
