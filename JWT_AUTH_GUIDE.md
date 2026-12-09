# Step-by-Step Guide: JWT Authentication in MarginGuard

This document explains how **JSON Web Token (JWT)** authentication is implemented in MarginGuard, how each file works, and how to test and use it from `curl`, Swagger UI, and React.

---

## 1. How JWT Authentication Works

```mermaid
sequenceDiagram
    participant Client as React PWA / Client
    participant Auth as POST /api/v1/auth/login
    participant Guard as get_current_user (security.py)
    participant Protected as GET /api/v1/auth/me

    Client->>Auth: { email, password }
    Auth->>Auth: Verify bcrypt password hash
    Auth-->>Client: 200 OK { access_token, token_type: "bearer", expires_in }

    Client->>Protected: Authorization: Bearer <access_token>
    Protected->>Guard: Extract & decode JWT (HS256 + JWT_SECRET_KEY)
    Guard-->>Protected: TokenPayload(sub, role, exp)
    Protected-->>Client: 200 OK { email, role }
```

A JWT has three Base64URL-encoded parts separated by dots (`header.payload.signature`):
1. **Header:** Algorithm (`HS256`) and token type (`JWT`).
2. **Payload (Claims):** `sub` (user email), `role` (`owner` or `store_manager`), and `exp` (expiration Unix timestamp).
3. **Signature:** HMAC-SHA256 hash signed with `JWT_SECRET_KEY` from `.env` so any tampering invalidates the token.

---

## 2. Step-by-Step Implementation Breakdown

### Step 1: Environment & Settings
- **File:** [backend/.env.example](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/.env.example) and [config.py](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/app/core/config.py)
- **What it does:** Loads `JWT_SECRET_KEY`, `JWT_ALGORITHM` (`HS256`), and `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` (`60`) via `pydantic-settings`.
- **Rule:** Never hardcode `JWT_SECRET_KEY` in Python files; always set it in `.env`.

### Step 2: Dependencies
- **File:** [pyproject.toml](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/pyproject.toml)
- **Packages:**
  - `pyjwt>=2.10.0`: Signs and verifies JWT tokens.
  - `bcrypt>=4.2.0`: Hashes and verifies passwords securely.

### Step 3: Security Utilities & FastAPI Dependency
- **File:** [security.py](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/app/core/security.py)
- **Key Functions:**
  - `hash_password(password)` / `verify_password(plain, hashed)`: Salted `bcrypt` password verification.
  - `create_access_token(subject, role, settings)`: Generates a signed JWT with `sub`, `role`, and `exp`.
  - `decode_access_token(token, settings)`: Validates signature & expiration; raises `401 Unauthorized` on expired or tampered tokens without leaking internal errors.
  - `get_current_user`: FastAPI `Depends(get_current_user)` dependency using `HTTPBearer`. Add this to any route you want to protect.

### Step 4: Auth Routes & Router Registration
- **Files:** [routes_auth.py](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/app/api/routes_auth.py) and [main.py](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/app/main.py)
- **Endpoints:**
  - `POST /api/v1/auth/login`: Validates email + password and returns `{ "access_token": "...", "token_type": "bearer", "expires_in": 3600 }`.
  - `GET /api/v1/auth/me`: Protected endpoint requiring `Authorization: Bearer <token>`.

### Step 5: Offline Unit Tests
- **File:** [test_auth.py](file:///d:/Pravin/Projects/ai-learning-end-to-end/backend/tests/unit/test_auth.py)
- **Covers:** Password hashing, token creation/decoding, expired token `401` rejection, full `/login` -> `/me` flow, and missing-token `401` rejection.

---

## 3. How to Test It Step by Step

### 1. Set `JWT_SECRET_KEY` in `.env`
Generate a strong random secret and add it to `.env`:
```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```
Paste into `.env`:
```env
JWT_SECRET_KEY=<your-generated-secret>
```

### 2. Start the Backend
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000
```

### 3. Login to Get a JWT Token
Demo accounts in `routes_auth.py`:
- Owner: `owner@marginguard.local` / `ChangeMe123!`
- Store Manager: `manager@marginguard.local` / `Manager123!`

```powershell
curl -X POST http://localhost:8000/api/v1/auth/login `
  -H "Content-Type: application/json" `
  -d '{"email":"owner@marginguard.local","password":"ChangeMe123!"}'
```

### 4. Call a Protected Route (`/api/v1/auth/me`)
```powershell
curl http://localhost:8000/api/v1/auth/me `
  -H "Authorization: Bearer <YOUR_ACCESS_TOKEN>"
```

### 5. Protecting New Routes (For Developers)
To require a valid JWT on any new FastAPI endpoint (e.g., invoice upload or approval):
```python
from fastapi import Depends
from app.core.security import TokenPayload, get_current_user

@router.post("/api/v1/invoices/upload")
async def upload_invoice(current_user: TokenPayload = Depends(get_current_user)):
    # current_user.sub -> user email
    # current_user.role -> "owner" | "store_manager"
    ...
```

### 6. Using JWT from React (`fetch`)
```typescript
const res = await fetch(`${API_BASE}/api/v1/auth/me`, {
  headers: {
    Authorization: `Bearer ${accessToken}`,
  },
});
```
