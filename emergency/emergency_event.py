# emergency/emergency_event.py
from datetime import datetime, timezone
from enum import Enum
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field


class EmergencyStatus(str, Enum):
    IDLE = "idle"
    CONFIRMATION_REQUIRED = "confirmation_required"
    ACTIVATED = "activated"
    CANCELLED = "cancelled"


class EmergencyLocation(BaseModel):
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    address: Optional[str] = None
    is_available: bool = False
    provider: Optional[str] = None
    is_demo: bool = False
    accuracy: Optional[str] = None
    status: Optional[str] = None


class EmergencyEvent(BaseModel):
    event_id: str
    status: EmergencyStatus = EmergencyStatus.IDLE
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    source: str = "voice"
    reason: Optional[str] = None
    user_id: Optional[str] = None
    user_name: Optional[str] = None
    location: Optional[EmergencyLocation] = None
    navigation_context: Optional[Dict[str, Any]] = None
    cancellation_reason: Optional[str] = None
    contact_name: Optional[str] = None
    contact_number: Optional[str] = None
    dispatch_log: List[Dict[str, Any]] = Field(default_factory=list)

