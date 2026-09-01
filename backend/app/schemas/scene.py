# backend/app/schemas/scene.py
from pydantic import BaseModel, Field
from typing import List, Optional
from .safety_event import SafetyEvent


class DetectedObject(BaseModel):
    name: str = Field(description="Object class name")
    direction: str = Field(description="Direction sector: left, ahead, right")
    distance: str = Field(description="Distance estimation: very close, close, medium distance, far")
    hazard: bool = Field(description="True if classified as a safety hazard")
    center_x: Optional[float] = Field(default=None, description="Horizontal center coordinate in frame")
    center_y: Optional[float] = Field(default=None, description="Vertical center coordinate in frame")
    confidence: Optional[float] = Field(default=1.0, description="Detection confidence score 0.0 to 1.0")
    confidence_level: Optional[str] = Field(default="HIGH", description="Confidence tier: HIGH, MEDIUM")
    box_area: Optional[float] = Field(default=None, description="Bounding box area in pixels")


class SceneAnalysisResponse(BaseModel):
    caption: str = Field(description="BLIP generated scene caption")
    objects: List[DetectedObject] = Field(default_factory=list, description="List of detected objects with depth & direction")
    warnings: List[str] = Field(default_factory=list, description="Immediate voice/hazard warning messages")
    safety_events: List[SafetyEvent] = Field(default_factory=list, description="Structured visual safety events")
    final_description: str = Field(description="Fused comprehensive scene description")
