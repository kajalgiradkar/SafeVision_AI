# backend/app/schemas/emergency.py
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from emergency.emergency_event import EmergencyStatus, EmergencyLocation


class EmergencyActivateRequest(BaseModel):
    source: str = Field(default="api", description="Trigger source: voice, api, button")
    reason: Optional[str] = Field(default=None, description="Reason for activation")
    require_confirmation: bool = Field(default=True, description="Whether confirmation is required before dispatch")


class EmergencyConfirmRequest(BaseModel):
    event_id: Optional[str] = Field(default=None, description="Optional ID of event being confirmed")


class EmergencyCancelRequest(BaseModel):
    reason: Optional[str] = Field(default="user_cancelled", description="Reason for emergency cancellation")


class EmergencyStatusResponse(BaseModel):
    event_id: str
    status: EmergencyStatus
    message: str
    timestamp: str
    source: str
    reason: Optional[str] = None
    location: Optional[EmergencyLocation] = None
    navigation_context: Optional[Dict[str, Any]] = None
    cancellation_reason: Optional[str] = None
    dispatch_log: List[Dict[str, Any]] = Field(default_factory=list)
