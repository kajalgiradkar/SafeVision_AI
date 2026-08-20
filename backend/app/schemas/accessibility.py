# backend/app/schemas/accessibility.py
from pydantic import BaseModel, Field
from typing import Optional


class AccessibilityAnalysisRequest(BaseModel):
    latitude: Optional[float] = Field(default=None, description="Latitude coordinate", example=21.1458)
    longitude: Optional[float] = Field(default=None, description="Longitude coordinate", example=79.0882)
    polyline: Optional[str] = Field(default=None, description="Optional encoded polyline string for route accessibility")
    radius: Optional[int] = Field(default=150, description="OSM search radius in meters", ge=50, le=1000)


class AccessibilityAnalysisResponse(BaseModel):
    footpath: bool = Field(description="Footpath/sidewalk available (Weight: 25%)")
    crossing: str = Field(description="Road crossing safety: safe, moderate, none (Weight: 20%)")
    crowd: str = Field(description="Crowd density: low, medium, high (Weight: 15%)")
    construction: bool = Field(description="Construction zones present (Weight: 15%)")
    drain: bool = Field(description="Open drains/potholes present (Weight: 15%)")
    traffic: str = Field(description="Traffic level: low, medium, high (Weight: 10%)")
    score: int = Field(description="Calculated accessibility score from 0 to 100", ge=0, le=100)
    summary: str = Field(description="Formatted summary string")
