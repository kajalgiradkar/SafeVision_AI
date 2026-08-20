# backend/app/schemas/navigation.py
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any


class OriginLocation(BaseModel):
    latitude: float = Field(description="Origin latitude coordinate", example=21.1458)
    longitude: float = Field(description="Origin longitude coordinate", example=79.0882)


class RouteSearchRequest(BaseModel):
    origin: OriginLocation = Field(description="Origin geographical coordinates")
    destination: str = Field(description="Destination address or landmark name", example="Nagpur Railway Station")


class RouteItem(BaseModel):
    route_id: int = Field(description="1-indexed route identifier")
    summary: str = Field(description="Road / path summary name")
    distance: str = Field(description="Formatted human-readable distance (e.g. '1.5 km')")
    duration: str = Field(description="Formatted human-readable duration (e.g. '18 mins')")
    distance_meters: int = Field(description="Distance in meters")
    duration_seconds: int = Field(description="Duration in seconds")
    accessibility_score: int = Field(description="Accessibility Score from 0 to 100", ge=0, le=100)
    features: Dict[str, Any] = Field(description="Accessibility parameters (footpath, crossing, crowd, etc.)")
    recommended: bool = Field(description="True if this route is recommended as the safest path")


class RouteSearchResponse(BaseModel):
    origin_address: Optional[str] = Field(default=None, description="Resolved origin address")
    destination_address: str = Field(description="Resolved destination address")
    routes: List[RouteItem] = Field(description="List of available routes with accessibility scores")
    recommended_route_id: Optional[int] = Field(default=None, description="ID of the safest recommended route")
    recommendation_message: str = Field(description="Voice/TTS recommendation statement")


class NavigationStatusResponse(BaseModel):
    active: bool = Field(default=False, description="Whether active navigation is in progress")
    destination: Optional[str] = Field(default=None, description="Active destination address")
    recommended_route: Optional[int] = Field(default=None, description="Active recommended route ID")
    next_instruction: Optional[str] = Field(default=None, description="Next navigation guidance instruction")
    distance_remaining: Optional[str] = Field(default=None, description="Estimated distance remaining")
    current_accessibility_score: Optional[int] = Field(default=None, description="Accessibility score of current path")
