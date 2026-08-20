# backend/app/services/navigation_service.py
import sys
from pathlib import Path
from typing import Optional, List

ROOT = Path(__file__).resolve().parents[3]
NAV_DIR = ROOT / "AI Accessibility + Safe Path Recomendation"
for p in (str(ROOT), str(NAV_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from location.geocoder_service import GeocoderService
from maps.directions_service import DirectionsService
from accessibility.accessibility_analyzer import AccessibilityAnalyzer
from accessibility.score_engine import AccessibilityScoreEngine
from backend.app.schemas.navigation import (
    RouteSearchRequest,
    RouteSearchResponse,
    RouteItem,
    NavigationStatusResponse,
)


class NavigationService:
    def __init__(self):
        self.geocoder = GeocoderService()
        self.directions = DirectionsService()
        self.analyzer = AccessibilityAnalyzer()
        self.score_engine = AccessibilityScoreEngine()

        # In-memory navigation state
        self._active: bool = False
        self._destination_address: Optional[str] = None
        self._recommended_route_id: Optional[int] = None
        self._next_instruction: Optional[str] = None
        self._distance_remaining: Optional[str] = None
        self._current_accessibility_score: Optional[int] = None

    def search_routes(self, request: RouteSearchRequest) -> RouteSearchResponse:
        """Geocode destination, retrieve walking routes, evaluate accessibility, and rank routes."""
        # 1. Geocode destination
        dest_lat, dest_lng, dest_address = self.geocoder.get_coordinates(request.destination)
        if dest_lat is None or dest_lng is None:
            raise ValueError(f"Destination '{request.destination}' could not be resolved.")

        # 2. Reverse geocode origin for clean address representation
        origin_address = self.geocoder.get_address(
            request.origin.latitude,
            request.origin.longitude
        )

        destination_coords = f"{dest_lat},{dest_lng}"

        # 3. Fetch candidate walking routes from Directions API
        routes_raw = self.directions.get_routes(
            request.origin.latitude,
            request.origin.longitude,
            destination_coords
        )

        if not routes_raw:
            raise ValueError(f"No walking routes found between origin and '{dest_address}'.")

        # 4. Evaluate accessibility score for each candidate route
        evaluated: List[dict] = []
        for idx, r in enumerate(routes_raw, start=1):
            access_data = self.analyzer.analyze(r)
            score = self.score_engine.calculate(access_data)

            evaluated.append({
                "route_id": idx,
                "route_obj": r,
                "summary": r.summary,
                "distance": r.distance_text,
                "duration": r.duration_text,
                "distance_meters": r.distance_value,
                "duration_seconds": r.duration_value,
                "accessibility_score": score,
                "features": access_data.to_dict(),
            })

        # 5. Rank routes: Primary = Accessibility Score (descending), Secondary = duration (ascending)
        ranked = sorted(
            evaluated,
            key=lambda item: (item["accessibility_score"], -item["duration_seconds"], -item["distance_meters"]),
            reverse=True
        )

        recommended_id = ranked[0]["route_id"]
        best_summary = ranked[0]["summary"]
        best_score = ranked[0]["accessibility_score"]

        # Build response items
        route_items: List[RouteItem] = []
        for item in evaluated:
            is_rec = (item["route_id"] == recommended_id)
            route_items.append(
                RouteItem(
                    route_id=item["route_id"],
                    summary=item["summary"],
                    distance=item["distance"],
                    duration=item["duration"],
                    distance_meters=item["distance_meters"],
                    duration_seconds=item["duration_seconds"],
                    accessibility_score=item["accessibility_score"],
                    features=item["features"],
                    recommended=is_rec
                )
            )

        recommendation_msg = (
            f"Route {recommended_id} via {best_summary} is recommended as the safest path "
            f"with an accessibility score of {best_score} out of 100."
        )

        # Update in-memory navigation state
        self._active = True
        self._destination_address = dest_address
        self._recommended_route_id = recommended_id
        self._next_instruction = f"Follow {best_summary} towards {dest_address}."
        self._distance_remaining = ranked[0]["distance"]
        self._current_accessibility_score = best_score

        return RouteSearchResponse(
            origin_address=origin_address,
            destination_address=dest_address,
            routes=route_items,
            recommended_route_id=recommended_id,
            recommendation_message=recommendation_msg
        )

    def get_status(self) -> NavigationStatusResponse:
        """Return current in-memory navigation state."""
        return NavigationStatusResponse(
            active=self._active,
            destination=self._destination_address,
            recommended_route=self._recommended_route_id,
            next_instruction=self._next_instruction,
            distance_remaining=self._distance_remaining,
            current_accessibility_score=self._current_accessibility_score
        )

    def reset_status(self):
        """Reset active navigation state."""
        self._active = False
        self._destination_address = None
        self._recommended_route_id = None
        self._next_instruction = None
        self._distance_remaining = None
        self._current_accessibility_score = None
