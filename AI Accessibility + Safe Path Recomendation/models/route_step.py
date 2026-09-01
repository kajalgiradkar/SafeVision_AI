# AI Accessibility + Safe Path Recomendation/models/route_step.py
from typing import Optional, Dict, Any


class RouteStep:
    """
    Represents an individual turn-by-turn navigation step in a route.
    """

    def __init__(
        self,
        instruction: str,
        distance_meters: int,
        duration_seconds: int,
        start_latitude: float,
        start_longitude: float,
        end_latitude: float,
        end_longitude: float,
        maneuver: Optional[str] = None,
        polyline: Optional[str] = None
    ):
        self.instruction: str = instruction
        self.distance_meters: int = distance_meters
        self.duration_seconds: int = duration_seconds
        self.start_latitude: float = start_latitude
        self.start_longitude: float = start_longitude
        self.end_latitude: float = end_latitude
        self.end_longitude: float = end_longitude
        self.maneuver: Optional[str] = maneuver
        self.polyline: Optional[str] = polyline

    @property
    def start_lat(self) -> float:
        return self.start_latitude

    @property
    def start_lng(self) -> float:
        return self.start_longitude

    @property
    def end_lat(self) -> float:
        return self.end_latitude

    @property
    def end_lng(self) -> float:
        return self.end_longitude

    def to_dict(self) -> Dict[str, Any]:
        """Convert step data into a dictionary representation."""
        return {
            "instruction": self.instruction,
            "distance_meters": self.distance_meters,
            "duration_seconds": self.duration_seconds,
            "maneuver": self.maneuver,
            "start_latitude": self.start_latitude,
            "start_longitude": self.start_longitude,
            "end_latitude": self.end_latitude,
            "end_longitude": self.end_longitude,
            "start_lat": self.start_latitude,
            "start_lng": self.start_longitude,
            "end_lat": self.end_latitude,
            "end_lng": self.end_longitude,
            "polyline": self.polyline
        }

    def __repr__(self) -> str:
        return (
            f"RouteStep(instruction='{self.instruction}', "
            f"distance={self.distance_meters}m, "
            f"duration={self.duration_seconds}s, "
            f"maneuver={self.maneuver})"
        )
