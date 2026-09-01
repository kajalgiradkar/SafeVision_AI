import re
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, field_validator
from emergency.emergency_event import EmergencyStatus, EmergencyLocation


class EmergencyActivateRequest(BaseModel):
    source: str = Field(default="api", description="Trigger source: voice, api, button")
    reason: Optional[str] = Field(default=None, description="Reason for activation")
    require_confirmation: bool = Field(default=True, description="Whether confirmation is required before dispatch")


class EmergencyConfirmRequest(BaseModel):
    event_id: Optional[str] = Field(default=None, description="Optional ID of event being confirmed")
    user_id: Optional[str] = Field(default=None, description="Optional User Account ID")
    user_name: Optional[str] = Field(default=None, description="Name of the user sending the SOS")
    latitude: Optional[float] = Field(default=None, description="Current latitude coordinate")
    longitude: Optional[float] = Field(default=None, description="Current longitude coordinate")
    address: Optional[str] = Field(default=None, description="Human-readable address")
    contact_name: Optional[str] = Field(default=None, description="Selected contact name")
    contact_number: Optional[str] = Field(default=None, description="Selected contact phone number")

    @field_validator("contact_number")
    @classmethod
    def validate_contact_number(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        cleaned = re.sub(r"[\s\-\(\)\.]", "", v.strip())
        if not cleaned:
            raise ValueError("Contact phone number cannot be blank.")
        # Plausible international phone number format: optional +, 7 to 15 digits
        if not re.match(r"^\+?[0-9]{7,15}$", cleaned):
            raise ValueError("Invalid phone number format. Must contain 7 to 15 digits.")
        return cleaned


class EmergencyCancelRequest(BaseModel):
    reason: Optional[str] = Field(default="user_cancelled", description="Reason for emergency cancellation")


class EmergencyStatusResponse(BaseModel):
    event_id: str
    status: EmergencyStatus
    message: str
    timestamp: str
    source: str
    reason: Optional[str] = None
    user_name: Optional[str] = None
    location: Optional[EmergencyLocation] = None
    navigation_context: Optional[Dict[str, Any]] = None
    cancellation_reason: Optional[str] = None
    contact_name: Optional[str] = None
    contact_number: Optional[str] = None
    dispatch_log: List[Dict[str, Any]] = Field(default_factory=list)

