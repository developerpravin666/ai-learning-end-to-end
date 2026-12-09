# 01. Where the Python Project Starts & How Requests Flow

If you are opening the `backend/` folder for the first time, here is the exact execution order from the moment you run `uvicorn`.

---

## 1. The Starting Point (`uvicorn app.main:app`)

When you run:
```powershell
cd backend
uvicorn app.main:app --reload --port 8000
```

Here is what happens step by step:

1. **`uvicorn` looks inside `backend/app/main.py`** for the variable named `app`.
2. **`app = create_app()` executes:**
   - Calls `get_settings()` in [config.py](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/app/core/config.py) to read `.env` once and cache all settings (`GEMINI_API_KEY`, `JWT_SECRET_KEY`, `DATABASE_URL`, thresholds).
   - Calls `configure_logging(settings.log_level)` in [logging.py](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/app/core/logging.py) so every log line is clean JSON.
   - Creates the `FastAPI(...)` app instance.
   - Attaches `CORSMiddleware` so the React frontend (`http://localhost:5173`) is allowed to call the backend (`http://localhost:8000`).
   - Registers route files:
     - `health_router` ([routes_health.py](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/app/api/routes_health.py))
     - `auth_router` ([routes_auth.py](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/app/api/routes_auth.py))
3. **Server is now listening** on `http://localhost:8000` (and interactive API docs are auto-generated at `http://localhost:8000/docs`).

---

## 2. What Happens When a Request Arrives

```mermaid
flowchart TD
    A["Client (React / curl / Swagger)"] -->|"HTTP Request"| B["Uvicorn ASGI Server"]
    B --> C["FastAPI CORS Middleware"]
    C --> D{"Route Match?"}
    D -->|"/health"| E["routes_health.py"]
    D -->|"/api/v1/auth/login"| F["routes_auth.py -> verify_password + create_access_token"]
    D -->|"/api/v1/auth/me"| G["Depends(get_current_user) in security.py"]
    G -->|"Valid JWT"| H["routes_auth.py -> return user profile"]
    G -->|"Missing/Expired JWT"| I["401 Unauthorized"]
```

### Example: Protected Endpoint Lifecycle
1. React sends `GET /api/v1/auth/me` with header `Authorization: Bearer <token>`.
2. FastAPI sees `current_user: Annotated[TokenPayload, Depends(get_current_user)]`.
3. Before running the route function, FastAPI automatically runs `get_current_user()` in [security.py](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/app/core/security.py).
4. `get_current_user()` extracts the token, verifies the signature using `JWT_SECRET_KEY`, and checks expiration.
5. If valid, your route receives `current_user.sub` (email) and `current_user.role` (`owner` or `store_manager`). If invalid, FastAPI immediately returns `401 Unauthorized`.
