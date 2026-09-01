# backend/app/schemas/navigation.py
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any


class OriginLocation(BaseModel):
    latitude: float = Field(description="Origin latitude coordinate", example=21.1458)
    longitude: float = Field(description="Origin longitude coordinate", example=79.0882)


class RouteSearchRequest(BaseModel):
    origin: OriginLocation = Field(description="Origin geographical coordinates")
    destination: str = Field(description="Destination address or landmark name", example="Nagpur Railway Station")
    travel_mode: Optional[str] = Field(default="walking", description="Travel mode: walking, driving, bicycling, transit")


class RouteStepItem(BaseModel):
    instruction: str = Field(description="Turn-by-turn guidance instruction text")
    distance_meters: int = Field(description="Step distance in meters")
    duration_seconds: int = Field(description="Step duration in seconds")
    maneuver: Optional[str] = Field(default=None, description="Maneuver action (e.g. turn-right, turn-left)")
    start_latitude: float = Field(description="Step start latitude coordinate")
    start_longitude: float = Field(description="Step start longitude coordinate")
    end_latitude: float = Field(description="Step end latitude coordinate")
    end_longitude: float = Field(description="Step end longitude coordinate")
    polyline: Optional[str] = Field(default=None, description="Step polyline points if available")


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
    steps: List[RouteStepItem] = Field(default_factory=list, description="Turn-by-turn navigation steps")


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


class NavigationStartRequest(BaseModel):
    route_id: Optional[int] = Field(default=None, description="Selected route ID to navigate (defaults to recommended route)")
    destination_address: Optional[str] = Field(default=None, description="Active destination address")
    session_id: Optional[str] = Field(default=None, description="Client session ID for multi-tenant isolation")


class NavigationUpdateRequest(BaseModel):
    latitude: float = Field(description="Current latitude coordinate")
    longitude: float = Field(description="Current longitude coordinate")
    session_id: Optional[str] = Field(default=None, description="Client session ID for multi-tenant isolation")


class NavigationUpdateResponse(BaseModel):
    event: str = Field(description="Navigation event type (ON_TRACK, APPROACH, TURN_NOW, ARRIVED, OFF_ROUTE)")
    step_index: int = Field(description="Current step index (0-indexed)")
    total_steps: int = Field(description="Total number of steps in the route")
    instruction: str = Field(description="Turn-by-turn guidance instruction text")
    distance_to_step_end: float = Field(description="Distance in meters to the end of the current step")
    distance_remaining_total: float = Field(description="Total remaining distance in meters to destination")
    should_announce: bool = Field(description="Whether mobile client should announce this update via TTS")
    announcement_text: str = Field(description="Spoken announcement text")
    is_arrived: bool = Field(description="True if user has arrived at destination")
    is_off_route: bool = Field(description="True if user has deviated from route")


class RerouteRequest(BaseModel):
    latitude: float = Field(description="Current off-route latitude")
    longitude: float = Field(description="Current off-route longitude")

