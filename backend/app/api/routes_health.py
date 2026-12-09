"""Health and readiness endpoints."""

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    """Standard liveness/readiness response schema."""

    status: str
    service: str = "marginguard-api"


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Liveness probe confirming the API process is running."""
    return HealthResponse(status="ok")


@router.get("/ready", response_model=HealthResponse)
async def readiness_check() -> HealthResponse:
    """Readiness probe (extend with PostgreSQL ping when DB pool is wired)."""
    return HealthResponse(status="ready")


@router.post("/test-post", response_model=HealthResponse)
async def test_post(data: str) -> HealthResponse:
    """ "Test Post endpoint to check if API is working or not"""
    return HealthResponse(status="ok", service=data)
