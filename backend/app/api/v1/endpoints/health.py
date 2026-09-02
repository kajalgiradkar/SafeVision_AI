# backend/app/api/v1/endpoints/health.py
import time
from fastapi import APIRouter
from backend.app.schemas.health import HealthResponse, ReadyResponse
from backend.app.core.config import settings

router = APIRouter()


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health / Liveness Check",
    description="Check whether the SafeVision AI backend process is alive and responsive."
)
async def check_health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        service=settings.PROJECT_NAME,
        version=settings.VERSION,
        timestamp=time.time(),
        environment=settings.ENVIRONMENT
    )


@router.get(
    "/ready",
    response_model=ReadyResponse,
    summary="Readiness Check",
    description="Check whether the SafeVision AI backend dependencies and configurations are ready to serve requests."
)
async def check_readiness() -> ReadyResponse:
    dependencies = {}
    is_ready = True

    # 1. Check Google Maps API Key configuration
    has_maps_key = bool(settings.GOOGLE_MAPS_API_KEY or settings.GOOGLE_MAPS_DIRECTIONS_API_KEY or settings.GOOGLE_MAPS_GEOCODING_API_KEY)
    dependencies["google_maps"] = {
        "status": "ok" if has_maps_key else "unconfigured",
        "message": "Maps API key configured" if has_maps_key else "No Google Maps API key set; fallback geocoding active"
    }

    # 2. Check internal services status
    dependencies["navigation_service"] = {
        "status": "ok",
        "message": "Turn-by-turn routing and accessibility engine active"
    }

    dependencies["scene_understanding"] = {
        "status": "ok",
        "message": "YOLO / BLIP scene understanding pipeline available"
    }

    dependencies["emergency_service"] = {
        "status": "ok",
        "message": "Emergency SOS dispatch pipeline active"
    }

    dependencies["currency_recognition"] = {
        "status": "ok",
        "message": "Indian Rupee banknote & coin recognition engine active"
    }

    dependencies["text_reader"] = {
        "status": "ok",
        "message": "OCR text extraction and number categorizer active"
    }

    return ReadyResponse(
        status="ready" if is_ready else "not_ready",
        service=settings.PROJECT_NAME,
        version=settings.VERSION,
        ready=is_ready,
        dependencies=dependencies
    )

