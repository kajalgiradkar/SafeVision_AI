# backend/app/api/v1/endpoints/emergency.py
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional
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
    request: Optional[EmergencyActivateRequest] = None,
    service: EmergencyService = Depends(get_emergency_service)
) -> EmergencyStatusResponse:
    source = request.source if request else "api"
    reason = request.reason if request else None
    require_confirmation = request.require_confirmation if request else True
    try:
        event = service.activate(
            source=source,
            reason=reason,
            require_confirmation=require_confirmation
        )
        msg = (
            "Emergency alert requires confirmation."
            if event.status.value == "confirmation_required"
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
            contact_name=event.contact_name,
            contact_number=event.contact_number,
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
    request: Optional[EmergencyConfirmRequest] = None,
    service: EmergencyService = Depends(get_emergency_service)
) -> EmergencyStatusResponse:
    if request is None or not request.contact_number or not request.contact_number.strip():
        raise HTTPException(
            status_code=400,
            detail="Emergency contact phone number is required to confirm SOS alert dispatch."
        )
    try:
        event = service.confirm(
            latitude=request.latitude,
            longitude=request.longitude,
            address=request.address,
            contact_name=request.contact_name,
            contact_number=request.contact_number,
            user_name=request.user_name,
            user_id=request.user_id,
            event_id=request.event_id
        )
        msg = f"Emergency alert activated for {event.user_name or 'User'}. Alert queued for {event.contact_name or 'Emergency Contact'}."
        return EmergencyStatusResponse(
            event_id=event.event_id,
            status=event.status,
            message=msg,
            timestamp=event.timestamp,
            source=event.source,
            reason=event.reason,
            user_name=event.user_name,
            location=event.location,
            navigation_context=event.navigation_context,
            cancellation_reason=event.cancellation_reason,
            contact_name=event.contact_name,
            contact_number=event.contact_number,
            dispatch_log=event.dispatch_log
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Emergency confirmation failed: {str(exc)}")


@router.post(
    "/emergency/cancel",
    response_model=EmergencyStatusResponse,
    summary="Cancel Emergency SOS",
    description="Cancel a pending or active emergency event."
)
async def cancel_emergency(
    request: Optional[EmergencyCancelRequest] = None,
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
            contact_name=event.contact_name,
            contact_number=event.contact_number,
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
        contact_name=event.contact_name,
        contact_number=event.contact_number,
        dispatch_log=event.dispatch_log
    )
