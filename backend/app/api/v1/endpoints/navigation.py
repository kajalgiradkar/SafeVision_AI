# backend/app/api/v1/endpoints/navigation.py
import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends
from backend.app.schemas.navigation import (
    RouteSearchRequest,
    RouteSearchResponse,
    NavigationStatusResponse,
    NavigationStartRequest,
    NavigationUpdateRequest,
    NavigationUpdateResponse,
    RerouteRequest,
)
from backend.app.services.navigation_service import NavigationService

logger = logging.getLogger("safevision.navigation")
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

    logger.info(f"DESTINATION_BACKEND='{request.destination}', origin=({request.origin.latitude}, {request.origin.longitude})")

    try:
        from starlette.concurrency import run_in_threadpool
        response = await run_in_threadpool(service.search_routes, request)
        best_r = response.routes[0] if response.routes else None
        logger.info(
            f"ROUTE_SEARCH_RESULT: destination='{request.destination}', routes_count={len(response.routes)}, "
            f"recommended_id={response.recommended_route_id}, best_summary='{best_r.summary if best_r else ''}', "
            f"best_dist='{best_r.distance if best_r else ''}', best_meters={best_r.distance_meters if best_r else 0}, "
            f"best_steps={len(best_r.steps) if best_r else 0}"
        )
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


@router.post(
    "/navigation/start",
    response_model=NavigationUpdateResponse,
    summary="Start Turn-by-Turn Navigation Session",
    description="Initializes turn-by-turn navigation on the backend for the selected route."
)
async def start_navigation(
    request: NavigationStartRequest,
    service: NavigationService = Depends(get_navigation_service)
) -> NavigationUpdateResponse:
    update = service.start_navigation(
        route_id=request.route_id,
        destination_address=request.destination_address,
        session_id=request.session_id
    )
    return NavigationUpdateResponse(
        event=update.event.value if hasattr(update.event, "value") else str(update.event),
        step_index=update.step_index,
        total_steps=update.total_steps,
        instruction=update.instruction,
        distance_to_step_end=update.distance_to_step_end,
        distance_remaining_total=update.distance_remaining_total,
        should_announce=update.should_announce,
        announcement_text=update.announcement_text,
        is_arrived=update.is_arrived,
        is_off_route=update.is_off_route
    )


@router.post(
    "/navigation/update",
    response_model=NavigationUpdateResponse,
    summary="Update GPS Coordinates During Navigation",
    description="Processes live GPS coordinates, updates active step progress, detects approach/turn-now/arrival/off-route events."
)
async def update_navigation(
    request: NavigationUpdateRequest,
    service: NavigationService = Depends(get_navigation_service)
) -> NavigationUpdateResponse:
    if not (-90.0 <= request.latitude <= 90.0) or not (-180.0 <= request.longitude <= 180.0):
        raise HTTPException(status_code=400, detail="Invalid GPS coordinates.")

    update = service.update_location(
        latitude=request.latitude,
        longitude=request.longitude,
        session_id=request.session_id
    )
    return NavigationUpdateResponse(
        event=update.event.value if hasattr(update.event, "value") else str(update.event),
        step_index=update.step_index,
        total_steps=update.total_steps,
        instruction=update.instruction,
        distance_to_step_end=update.distance_to_step_end,
        distance_remaining_total=update.distance_remaining_total,
        should_announce=update.should_announce,
        announcement_text=update.announcement_text,
        is_arrived=update.is_arrived,
        is_off_route=update.is_off_route
    )


@router.post(
    "/navigation/reroute",
    response_model=RouteSearchResponse,
    summary="Recalculate Route After Off-Route Deviation",
    description="Calculates a new route from current off-route coordinates to the active destination."
)
async def reroute_navigation(
    request: RerouteRequest,
    service: NavigationService = Depends(get_navigation_service)
) -> RouteSearchResponse:
    if not (-90.0 <= request.latitude <= 90.0) or not (-180.0 <= request.longitude <= 180.0):
        raise HTTPException(status_code=400, detail="Invalid GPS coordinates.")

    response = service.reroute(request.latitude, request.longitude)
    if not response:
        raise HTTPException(status_code=400, detail="No active destination to reroute or route calculation failed.")
    return response


@router.post(
    "/navigation/stop",
    summary="Stop Navigation Session",
    description="Stops active turn-by-turn navigation session and resets state."
)
async def stop_navigation(
    session_id: Optional[str] = None,
    service: NavigationService = Depends(get_navigation_service)
):
    service.stop_navigation(session_id=session_id)
    return {"status": "stopped", "message": "Navigation session stopped."}


@router.get(
    "/navigation/status",
    response_model=NavigationStatusResponse,
    summary="Get Navigation Status",
    description="Returns current in-memory navigation status and next instruction."
)
async def get_navigation_status(
    session_id: Optional[str] = None,
    service: NavigationService = Depends(get_navigation_service)
) -> NavigationStatusResponse:
    return service.get_status(session_id=session_id)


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

