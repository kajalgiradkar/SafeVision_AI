# backend/app/api/v1/endpoints/emergency.py
from fastapi import APIRouter, HTTPException, Depends
from emergency.emergency_service import EmergencyService
from backend.app.schemas.emergency import (
    EmergencyActivateRequest,
    EmergencyConfirmRequest,
    EmergencyCancelRequest,
    EmergencyStatusResponse,
)

router = APIRouter()

# Singleton emergency service
_emergency_service = None


def get_emergency_service() -> EmergencyService:
    global _emergency_service
    if _emergency_service is None:
        _emergency_service = EmergencyService()
    return _emergency_service


@router.post(
    "/emergency/activate",
    response_model=EmergencyStatusResponse,
    summary="Initiate Emergency SOS",
    description="Trigger an emergency event. By default requires confirmation before alert dispatch."
)
async def activate_emergency(
    request: EmergencyActivateRequest,
    service: EmergencyService = Depends(get_emergency_service)
) -> EmergencyStatusResponse:
    try:
        event = service.activate(
            source=request.source,
            reason=request.reason,
            require_confirmation=request.require_confirmation
        )
        msg = (
            "Emergency alert requires confirmation."
            if event.status == "confirmation_required"
            else "Emergency alert activated and contacts notified."
        )
        return EmergencyStatusResponse(
            event_id=event.event_id,
            status=event.status,
            message=msg,
            timestamp=event.timestamp,
            source=event.source,
            reason=event.reason,
            location=event.location,
            navigation_context=event.navigation_context,
            cancellation_reason=event.cancellation_reason,
            dispatch_log=event.dispatch_log
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Emergency activation failed: {str(exc)}")


@router.post(
    "/emergency/confirm",
    response_model=EmergencyStatusResponse,
    summary="Confirm Emergency SOS",
    description="Confirm a pending emergency activation to trigger safe mock SOS delivery."
)
async def confirm_emergency(
    request: EmergencyConfirmRequest = None,
    service: EmergencyService = Depends(get_emergency_service)
) -> EmergencyStatusResponse:
    try:
        event = service.confirm()
        return EmergencyStatusResponse(
            event_id=event.event_id,
            status=event.status,
            message="Emergency alert activated. Emergency contacts have been notified with your location.",
            timestamp=event.timestamp,
            source=event.source,
            reason=event.reason,
            location=event.location,
            navigation_context=event.navigation_context,
            cancellation_reason=event.cancellation_reason,
            dispatch_log=event.dispatch_log
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Emergency confirmation failed: {str(exc)}")


@router.post(
    "/emergency/cancel",
    response_model=EmergencyStatusResponse,
    summary="Cancel Emergency SOS",
    description="Cancel a pending or active emergency event."
)
async def cancel_emergency(
    request: EmergencyCancelRequest = None,
    service: EmergencyService = Depends(get_emergency_service)
) -> EmergencyStatusResponse:
    reason = request.reason if request else "user_cancelled"
    try:
        event = service.cancel(reason=reason)
        return EmergencyStatusResponse(
            event_id=event.event_id,
            status=event.status,
            message="Emergency alert cancelled.",
            timestamp=event.timestamp,
            source=event.source,
            reason=event.reason,
            location=event.location,
            navigation_context=event.navigation_context,
            cancellation_reason=event.cancellation_reason,
            dispatch_log=event.dispatch_log
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Emergency cancellation failed: {str(exc)}")


@router.get(
    "/emergency/status",
    response_model=EmergencyStatusResponse,
    summary="Get Emergency SOS Status",
    description="Query current active or pending emergency event state."
)
async def get_emergency_status(
    service: EmergencyService = Depends(get_emergency_service)
) -> EmergencyStatusResponse:
    event = service.get_status()
    msg = f"Current emergency status: {event.status.value}"
    return EmergencyStatusResponse(
        event_id=event.event_id,
        status=event.status,
        message=msg,
        timestamp=event.timestamp,
        source=event.source,
        reason=event.reason,
        location=event.location,
        navigation_context=event.navigation_context,
        cancellation_reason=event.cancellation_reason,
        dispatch_log=event.dispatch_log
    )
