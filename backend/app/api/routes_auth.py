"""Authentication routes for registering users and issuing/verifying JWT tokens."""

from enum import StrEnum
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.security import (
    TokenPayload,
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.db.models import User
from app.db.session import get_db_session

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


class UserRole(StrEnum):
    """Supported application user roles."""

    OWNER = "owner"
    STORE_MANAGER = "store_manager"
    CA = "ca"


class RegisterRequest(BaseModel):
    """Registration payload for creating a new user."""

    email: str = Field(..., min_length=3, max_length=254)
    password: str = Field(..., min_length=8, max_length=128)
    role: UserRole = UserRole.STORE_MANAGER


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
    """Authenticated user profile returned by /register and /me."""

    id: str | None = None
    email: str
    role: str


@router.post("/register", response_model=UserProfileResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> UserProfileResponse:
    """Create a new user account in PostgreSQL."""
    normalized_email = payload.email.strip().lower()
    existing = await session.scalar(select(User).where(User.email == normalized_email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=normalized_email,
        password_hash=hash_password(payload.password),
        role=payload.role.value,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return UserProfileResponse(id=user.id, email=user.email, role=user.role)


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> TokenResponse:
    """Authenticate user credentials against PostgreSQL and return a signed JWT."""
    normalized_email = payload.email.strip().lower()
    user = await session.scalar(select(User).where(User.email == normalized_email))
    if (
        user is None
        or not user.is_active
        or not verify_password(payload.password, user.password_hash)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(
        subject=user.email,
        role=user.role,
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
