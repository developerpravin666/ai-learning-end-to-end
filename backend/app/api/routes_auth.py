"""Authentication routes for issuing and verifying JWT access tokens."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.core.config import Settings, get_settings
from app.core.security import (
    TokenPayload,
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

# MVP in-memory user store; replace with PostgreSQL `users` table in Phase 2.
_DEMO_USERS: dict[str, dict[str, str]] = {
    "owner@marginguard.local": {
        "password_hash": hash_password("ChangeMe123!"),
        "role": "owner",
    },
    "manager@marginguard.local": {
        "password_hash": hash_password("Manager123!"),
        "role": "store_manager",
    },
}


class LoginRequest(BaseModel):
    """Credentials payload for JWT login."""

    email: str = Field(..., min_length=3, max_length=254)
    password: str = Field(..., min_length=6, max_length=128)


class TokenResponse(BaseModel):
    """Bearer JWT response returned on successful login."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int


class UserProfileResponse(BaseModel):
    """Authenticated user profile returned by /me."""

    email: str
    role: str


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    settings: Annotated[Settings, Depends(get_settings)],
) -> TokenResponse:
    """Authenticate user credentials and return a signed JWT access token."""
    user = _DEMO_USERS.get(payload.email.strip().lower())
    if user is None or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(
        subject=payload.email.strip().lower(),
        role=user["role"],
        settings=settings,
    )
    return TokenResponse(
        access_token=token,
        expires_in=settings.jwt_access_token_expire_minutes * 60,
    )


@router.get("/me", response_model=UserProfileResponse)
async def read_current_user(
    current_user: Annotated[TokenPayload, Depends(get_current_user)],
) -> UserProfileResponse:
    """Return the authenticated user's identity and role from their JWT."""
    return UserProfileResponse(email=current_user.sub, role=current_user.role)
