# backend/app/api/v1/endpoints/accessibility.py
from fastapi import APIRouter, HTTPException, Depends
from backend.app.schemas.accessibility import (
    AccessibilityAnalysisRequest,
    AccessibilityAnalysisResponse,
)
from backend.app.services.accessibility_service import AccessibilityService

router = APIRouter()

# Singleton service instance
_accessibility_service = None


def get_accessibility_service() -> AccessibilityService:
    global _accessibility_service
    if _accessibility_service is None:
        _accessibility_service = AccessibilityService()
    return _accessibility_service


@router.post(
    "/accessibility/analyze",
    response_model=AccessibilityAnalysisResponse,
    summary="Analyze Location or Route Accessibility",
    description="Calculates accessibility parameters and score (0-100) based on OpenStreetMap features for geographic coordinates or route polylines."
)
async def analyze_accessibility(
    request: AccessibilityAnalysisRequest,
    service: AccessibilityService = Depends(get_accessibility_service)
) -> AccessibilityAnalysisResponse:
    if (request.latitude is None or request.longitude is None) and not request.polyline:
        raise HTTPException(
            status_code=400,
            detail="Invalid request. Provide either latitude & longitude or a route polyline."
        )

    if request.latitude is not None and not (-90.0 <= request.latitude <= 90.0):
        raise HTTPException(status_code=400, detail="Latitude must be between -90 and 90.")

    if request.longitude is not None and not (-180.0 <= request.longitude <= 180.0):
        raise HTTPException(status_code=400, detail="Longitude must be between -180 and 180.")

    try:
        result = service.analyze(
            latitude=request.latitude,
            longitude=request.longitude,
            polyline=request.polyline,
            radius=request.radius or 150
        )
        return result
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Accessibility analysis failed: {str(exc)}"
        )
