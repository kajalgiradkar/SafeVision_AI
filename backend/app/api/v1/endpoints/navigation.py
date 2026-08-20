# backend/app/api/v1/endpoints/navigation.py
from fastapi import APIRouter, HTTPException, Depends
from backend.app.schemas.navigation import (
    RouteSearchRequest,
    RouteSearchResponse,
    NavigationStatusResponse,
)
from backend.app.services.navigation_service import NavigationService

router = APIRouter()

# Singleton service instance
_navigation_service = None


def get_navigation_service() -> NavigationService:
    global _navigation_service
    if _navigation_service is None:
        _navigation_service = NavigationService()
    return _navigation_service


@router.post(
    "/navigation/routes",
    response_model=RouteSearchResponse,
    summary="Search and Rank Walking Routes",
    description="Geocodes destination, queries Google Maps Directions API, performs OSM accessibility scoring on all candidates, and recommends the safest path."
)
async def search_routes(
    request: RouteSearchRequest,
    service: NavigationService = Depends(get_navigation_service)
) -> RouteSearchResponse:
    if not request.destination or not request.destination.strip():
        raise HTTPException(status_code=400, detail="Destination cannot be empty.")

    if not (-90.0 <= request.origin.latitude <= 90.0) or not (-180.0 <= request.origin.longitude <= 180.0):
        raise HTTPException(status_code=400, detail="Invalid origin coordinates.")

    try:
        response = service.search_routes(request)
        return response
    except ValueError as val_err:
        err_msg = str(val_err)
        if "could not be resolved" in err_msg.lower():
            raise HTTPException(status_code=404, detail=err_msg)
        elif "no walking routes" in err_msg.lower():
            raise HTTPException(status_code=404, detail=err_msg)
        else:
            raise HTTPException(status_code=400, detail=err_msg)
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"External navigation service failure: {str(exc)}"
        )


@router.get(
    "/navigation/status",
    response_model=NavigationStatusResponse,
    summary="Get Navigation State",
    description="Retrieves current active destination, recommended route, and guidance status."
)
async def get_navigation_status(
    service: NavigationService = Depends(get_navigation_service)
) -> NavigationStatusResponse:
    return service.get_status()


@router.post(
    "/navigation/reset",
    summary="Reset Navigation State",
    description="Clears current active navigation route."
)
async def reset_navigation(
    service: NavigationService = Depends(get_navigation_service)
):
    service.reset_status()
    return {"status": "reset", "message": "Navigation state cleared."}
