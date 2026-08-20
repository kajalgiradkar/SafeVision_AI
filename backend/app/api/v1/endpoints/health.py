# backend/app/api/v1/endpoints/health.py
from fastapi import APIRouter
from backend.app.schemas.health import HealthResponse

router = APIRouter()


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health Check",
    description="Check the operational status of the SafeVision AI backend."
)
async def check_health() -> HealthResponse:
    return HealthResponse(status="ok", service="SafeVision AI")
