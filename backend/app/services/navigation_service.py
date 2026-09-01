# backend/app/services/navigation_service.py
import sys
import threading
from pathlib import Path
from typing import Optional, List, Dict

ROOT = Path(__file__).resolve().parents[3]
NAV_DIR = ROOT / "AI Accessibility + Safe Path Recomendation"
for p in (str(ROOT), str(NAV_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from location.geocoder_service import GeocoderService
from maps.directions_service import DirectionsService
from accessibility.accessibility_analyzer import AccessibilityAnalyzer
from accessibility.score_engine import AccessibilityScoreEngine
from navigation.turn_by_turn_navigator import TurnByTurnNavigator, NavigationUpdate, NavigationEvent
from backend.app.schemas.navigation import (
    RouteSearchRequest,
    RouteSearchResponse,
    RouteItem,
    RouteStepItem,
    NavigationStatusResponse,
    OriginLocation,
)


class NavigationService:
    def __init__(self):
        self.geocoder = GeocoderService()
        self.directions = DirectionsService()
        self.analyzer = AccessibilityAnalyzer()
        self.score_engine = AccessibilityScoreEngine()
        self.navigator = TurnByTurnNavigator()

        # Multi-tenant isolated navigation sessions
        self._session_lock = threading.Lock()
        self._sessions: Dict[str, TurnByTurnNavigator] = {}

        # In-memory navigation state
        self._active: bool = False
        self._destination_address: Optional[str] = None
        self._recommended_route_id: Optional[int] = None
        self._next_instruction: Optional[str] = None
        self._distance_remaining: Optional[str] = None
        self._current_accessibility_score: Optional[int] = None
        self._evaluated_routes: dict = {}
        self._active_route = None
        self._last_reroute_time: float = 0.0
        self._reroute_count: int = 0

    def _get_navigator(self, session_id: Optional[str] = None) -> TurnByTurnNavigator:
        """Return dedicated session navigator or default singleton navigator."""
        if not session_id:
            return self.navigator
        with self._session_lock:
            if session_id not in self._sessions:
                self._sessions[session_id] = TurnByTurnNavigator()
            return self._sessions[session_id]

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

        # 3. Fetch candidate routes from Directions API
        mode = getattr(request, "travel_mode", None) or "walking"
        routes_raw = self.directions.get_routes(
            request.origin.latitude,
            request.origin.longitude,
            destination_coords,
            mode=mode
        )

        if not routes_raw:
            raise ValueError(f"No {mode} routes found between origin and '{dest_address}'.")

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
            r_obj = item["route_obj"]
            step_items = [
                RouteStepItem(
                    instruction=s.instruction,
                    distance_meters=s.distance_meters,
                    duration_seconds=s.duration_seconds,
                    maneuver=s.maneuver,
                    start_latitude=s.start_latitude,
                    start_longitude=s.start_longitude,
                    end_latitude=s.end_latitude,
                    end_longitude=s.end_longitude,
                    polyline=s.polyline
                )
                for s in getattr(r_obj, "steps", [])
            ]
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
                    recommended=is_rec,
                    steps=step_items
                )
            )

        recommendation_msg = (
            f"Route {recommended_id} via {best_summary} is recommended as the safest path "
            f"with an accessibility score of {best_score} out of 100."
        )

        # Update in-memory navigation state & Navigator
        self._evaluated_routes = {item["route_id"]: item["route_obj"] for item in evaluated}
        self._active_route = ranked[0]["route_obj"]
        self.navigator.set_route(self._active_route, destination_name=dest_address)

        self._active = True
        self._destination_address = dest_address
        self._recommended_route_id = recommended_id
        self._next_instruction = self.navigator.get_initial_instruction()
        self._distance_remaining = ranked[0]["distance"]
        self._current_accessibility_score = best_score

        return RouteSearchResponse(
            origin_address=origin_address,
            destination_address=dest_address,
            routes=route_items,
            recommended_route_id=recommended_id,
            recommendation_message=recommendation_msg
        )

    def start_navigation(
        self,
        route_id: Optional[int] = None,
        destination_address: Optional[str] = None,
        session_id: Optional[str] = None
    ) -> NavigationUpdate:
        """Explicitly start or configure turn-by-turn navigation session."""
        target_id = route_id or self._recommended_route_id
        nav = self._get_navigator(session_id)

        if target_id and target_id in self._evaluated_routes:
            self._active_route = self._evaluated_routes[target_id]
            self._recommended_route_id = target_id

        if destination_address:
            self._destination_address = destination_address

        if self._active_route:
            nav.set_route(self._active_route, destination_name=self._destination_address or "Destination")
            if not session_id:
                self.navigator.set_route(self._active_route, destination_name=self._destination_address or "Destination")
        elif destination_address:
            from models.route import Route
            from models.route_step import RouteStep
            fallback_step = RouteStep(
                instruction=f"Head towards {destination_address}",
                distance_meters=500,
                duration_seconds=360,
                start_latitude=21.1458,
                start_longitude=79.0882,
                end_latitude=21.1500,
                end_longitude=79.0900
            )
            fallback_route = Route(
                distance_text="500 m",
                distance_value=500,
                duration_text="6 mins",
                duration_value=360,
                summary=destination_address,
                polyline="",
                steps=[fallback_step]
            )
            nav.set_route(fallback_route, destination_name=destination_address)

        self._active = True
        self._next_instruction = nav.get_initial_instruction()

        initial_lat = self._active_route.steps[0].start_latitude if self._active_route and self._active_route.steps else 0.0
        initial_lng = self._active_route.steps[0].start_longitude if self._active_route and self._active_route.steps else 0.0

        update = nav.update_location(initial_lat, initial_lng)
        return update

    def update_location(
        self,
        latitude: float,
        longitude: float,
        session_id: Optional[str] = None
    ) -> NavigationUpdate:
        """Process GPS / location update and return turn-by-turn navigation update."""
        nav = self._get_navigator(session_id)
        if not nav.route and self._active_route:
            nav.set_route(self._active_route, destination_name=self._destination_address or "Destination")

        update = nav.update_location(latitude, longitude)
        self._active = nav.is_active
        self._next_instruction = update.instruction
        if update.distance_remaining_total > 1000:
            self._distance_remaining = f"{round(update.distance_remaining_total / 1000.0, 1)} km"
        else:
            self._distance_remaining = f"{int(update.distance_remaining_total)} m"
        return update

    def stop_navigation(self, session_id: Optional[str] = None):
        """Stop active navigation session and reset state."""
        nav = self._get_navigator(session_id)
        nav.stop()
        self.reset_status(session_id=session_id)

    def get_current_instruction(self, session_id: Optional[str] = None) -> str:
        """Return the active step instruction."""
        nav = self._get_navigator(session_id)
        return nav.get_current_instruction()

    def get_status(self, session_id: Optional[str] = None) -> NavigationStatusResponse:
        """Return current in-memory navigation state."""
        nav = self._get_navigator(session_id) if session_id else self.navigator
        active = nav.is_active
        instruction = nav.get_current_instruction() or self._next_instruction
        dest = getattr(nav, "destination_name", None)
        if not dest or dest == "Destination":
            dest = self._destination_address

        return NavigationStatusResponse(
            active=active,
            destination=dest,
            recommended_route=self._recommended_route_id,
            next_instruction=instruction,
            distance_remaining=self._distance_remaining,
            current_accessibility_score=self._current_accessibility_score
        )

    def reroute(self, current_latitude: float, current_longitude: float) -> Optional[RouteSearchResponse]:
        """
        Recalculate route from current off-route coordinates to the active destination.
        Returns the new RouteSearchResponse or None if rerouting failed.
        Includes debouncing and loop prevention.
        """
        import time
        if not self._destination_address:
            return None

        now = time.time()
        if now - self._last_reroute_time < 3.0:
            return None
        if self._reroute_count >= 10:
            return None

        self._last_reroute_time = now
        self._reroute_count += 1

        req = RouteSearchRequest(
            origin=OriginLocation(latitude=current_latitude, longitude=current_longitude),
            destination=self._destination_address
        )
        try:
            return self.search_routes(req)
        except Exception:
            return None

    def reset_status(self, session_id: Optional[str] = None):
        """Reset active navigation state."""
        if session_id and session_id in self._sessions:
            with self._session_lock:
                self._sessions[session_id].reset()
        self.navigator.reset()
        self._active = False
        self._destination_address = None
        self._recommended_route_id = None
        self._next_instruction = None
        self._distance_remaining = None
        self._current_accessibility_score = None
        self._reroute_count = 0
        self._last_reroute_time = 0.0


