# AI Accessibility + Safe Path Recomendation/navigation/navigation_simulator.py
import math
import time
from typing import List, Tuple, Optional, Callable, Dict, Any

from models.route import Route
from navigation.turn_by_turn_navigator import TurnByTurnNavigator, NavigationUpdate, haversine_distance


def interpolate_points(
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    step_meters: float = 8.0
) -> List[Tuple[float, float]]:
    """Interpolate coordinates between p1 and p2 at approximately step_meters intervals."""
    total_dist = haversine_distance(p1[0], p1[1], p2[0], p2[1])
    if total_dist <= step_meters:
        return [p1, p2]

    num_segments = max(1, int(math.ceil(total_dist / step_meters)))
    points = []
    for i in range(num_segments + 1):
        fraction = i / float(num_segments)
        lat = p1[0] + fraction * (p2[0] - p1[0])
        lng = p1[1] + fraction * (p2[1] - p1[1])
        points.append((lat, lng))
    return points


class NavigationSimulator:
    """
    Simulates real-time walking movement along a Route's trajectory.
    Feeds simulated GPS coordinates into TurnByTurnNavigator and emits step updates.
    """

    def __init__(
        self,
        route: Route,
        navigator: Optional[TurnByTurnNavigator] = None,
        step_interval_meters: float = 10.0,
        max_waypoints: int = 40,
        destination_name: str = "Destination"
    ):
        self.route = route
        self.navigator = navigator or TurnByTurnNavigator(route=route, destination_name=destination_name)
        self.step_interval_meters = step_interval_meters
        self.max_waypoints = max_waypoints
        self.destination_name = destination_name

        self.waypoints: List[Tuple[float, float]] = []
        self.current_index: int = 0
        self.is_running: bool = False
        self._generate_waypoints()

    def _generate_waypoints(self):
        """Construct fine-grained waypoint path from route polyline or steps."""
        raw_coords: List[Tuple[float, float]] = []

        # 1. Prefer decoded polyline coordinates
        if self.route.polyline:
            raw_coords = self.route.decode_polyline()

        # 2. Fallback to step start/end coordinates if polyline is unavailable or short
        if len(raw_coords) < 2 and self.route.steps:
            for step in self.route.steps:
                if not raw_coords or raw_coords[-1] != (step.start_latitude, step.start_longitude):
                    raw_coords.append((step.start_latitude, step.start_longitude))
                raw_coords.append((step.end_latitude, step.end_longitude))

        if len(raw_coords) < 2:
            self.waypoints = raw_coords
            return

        # Adapt step interval so simulation runs across ~20-40 representative waypoints
        total_route_dist = float(self.route.distance_value) if self.route.distance_value else 500.0
        effective_step_interval = max(self.step_interval_meters, total_route_dist / float(self.max_waypoints))

        # Interpolate between consecutive polyline points
        interpolated: List[Tuple[float, float]] = []
        for i in range(len(raw_coords) - 1):
            segment_pts = interpolate_points(raw_coords[i], raw_coords[i + 1], effective_step_interval)
            if interpolated and segment_pts:
                interpolated.extend(segment_pts[1:])
            else:
                interpolated.extend(segment_pts)

        self.waypoints = interpolated
        self.current_index = 0

    def reset(self):
        """Reset simulation back to start waypoint."""
        self.current_index = 0
        self.is_running = False
        if self.navigator:
            self.navigator.reset()
            self.navigator.set_route(self.route, self.destination_name)

    def get_total_waypoints(self) -> int:
        return len(self.waypoints)

    def get_current_location(self) -> Optional[Tuple[float, float]]:
        if not self.waypoints:
            return None
        idx = min(self.current_index, len(self.waypoints) - 1)
        return self.waypoints[idx]

    def is_finished(self) -> bool:
        return self.current_index >= len(self.waypoints)

    def tick(self) -> Tuple[Tuple[float, float], Optional[NavigationUpdate]]:
        """
        Advance one waypoint forward along the simulation path and return (location, navigation_update).
        """
        if not self.waypoints:
            return (0.0, 0.0), None

        if self.current_index >= len(self.waypoints):
            loc = self.waypoints[-1]
            update = self.navigator.update_location(loc[0], loc[1]) if self.navigator else None
            return loc, update

        loc = self.waypoints[self.current_index]
        self.current_index += 1

        update = None
        if self.navigator:
            update = self.navigator.update_location(loc[0], loc[1])

        return loc, update

    def inject_deviation(self, lat_offset: float = 0.005, lng_offset: float = 0.005) -> Tuple[Tuple[float, float], Optional[NavigationUpdate]]:
        """Inject simulated off-route coordinate deviation for testing."""
        curr_loc = self.get_current_location() or (21.1458, 79.0882)
        deviated_loc = (curr_loc[0] + lat_offset, curr_loc[1] + lng_offset)
        update = None
        if self.navigator:
            update = self.navigator.update_location(deviated_loc[0], deviated_loc[1])
        return deviated_loc, update

    def run_all(
        self,
        callback: Optional[Callable[[Tuple[float, float], NavigationUpdate, int, int], None]] = None,
        delay_seconds: float = 0.0
    ) -> List[NavigationUpdate]:
        """Execute complete simulation from start to finish, calling optional callback on each tick."""
        updates: List[NavigationUpdate] = []
        self.reset()
        total = len(self.waypoints)

        while not self.is_finished():
            idx = self.current_index
            loc, update = self.tick()
            if update:
                updates.append(update)
                if callback:
                    callback(loc, update, idx + 1, total)
            if delay_seconds > 0:
                time.sleep(delay_seconds)

        return updates
