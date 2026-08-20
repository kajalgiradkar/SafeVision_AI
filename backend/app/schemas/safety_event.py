# backend/app/schemas/safety_event.py
from pydantic import BaseModel, Field


class SafetyEvent(BaseModel):
    type: str = Field(default="hazard", description="Type of event: hazard, warning, or info")
    object: str = Field(description="Detected object name causing the event")
    direction: str = Field(description="Direction relative to user: left, ahead, or right")
    distance: str = Field(description="Estimated distance label: very close, close, medium distance, far")
    priority: str = Field(default="high", description="Priority level: high, medium, or low")
    message: str = Field(description="Human/TTS-friendly warning message")
