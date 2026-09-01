# AI Accessibility + Safe Path Recomendation/navigation/turn_by_turn_navigator.py
import math
from enum import Enum
from typing import List, Optional, Tuple, Dict, Any
from dataclasses import dataclass

from models.route import Route
from models.route_step import RouteStep


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great-circle distance between two points in meters using Haversine formula.
    """
    R = 6371000.0  # Earth's radius in meters
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = (math.sin(dphi / 2.0) ** 2 +
         math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2)
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return R * c


def point_to_segment_distance(
    p_lat: float, p_lng: float,
    a_lat: float, a_lng: float,
    b_lat: float, b_lng: float
) -> float:
    """Calculate minimum distance in meters from point P to line segment AB."""
    ab_dist = haversine_distance(a_lat, a_lng, b_lat, b_lng)
    if ab_dist == 0:
        return haversine_distance(p_lat, p_lng, a_lat, a_lng)

    # Convert coordinates to planar approximation around origin for projection
    avg_lat = math.radians((a_lat + b_lat) / 2.0)
    kx = 111320.0 * math.cos(avg_lat)
    ky = 110540.0

    px, py = (p_lng - a_lng) * kx, (p_lat - a_lat) * ky
    bx, by = (b_lng - a_lng) * kx, (b_lat - a_lat) * ky

    seg_len_sq = bx * bx + by * by
    if seg_len_sq == 0:
        return haversine_distance(p_lat, p_lng, a_lat, a_lng)

    t = max(0.0, min(1.0, (px * bx + py * by) / seg_len_sq))
    proj_lat = a_lat + t * (b_lat - a_lat)
    proj_lng = a_lng + t * (b_lng - a_lng)

    return haversine_distance(p_lat, p_lng, proj_lat, proj_lng)


def calculate_bearing(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate initial compass bearing (forward azimuth) between two points in degrees (0..360).
    """
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dlambda = math.radians(lon2 - lon1)
    x = math.sin(dlambda) * math.cos(phi2)
    y = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(dlambda)
    initial_bearing = math.atan2(x, y)
    compass_bearing = (math.degrees(initial_bearing) + 360.0) % 360.0
    return compass_bearing


class NavigationEvent(str, Enum):
    ON_TRACK = "ON_TRACK"
    APPROACH = "APPROACH"
    TURN_NOW = "TURN_NOW"
    STEP_COMPLETED = "STEP_COMPLETED"
    ARRIVED = "ARRIVED"
    OFF_ROUTE = "OFF_ROUTE"


@dataclass
class NavigationUpdate:
    event: NavigationEvent
    step_index: int
    total_steps: int
    instruction: str
    distance_to_step_end: float
    distance_remaining_total: float
    should_announce: bool
    announcement_text: str
    is_arrived: bool
    is_off_route: bool
    bearing: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event": self.event.value,
            "step_index": self.step_index,
            "total_steps": self.total_steps,
            "instruction": self.instruction,
            "distance_to_step_end": round(self.distance_to_step_end, 1),
            "distance_remaining_total": round(self.distance_remaining_total, 1),
            "should_announce": self.should_announce,
            "announcement_text": self.announcement_text,
            "is_arrived": self.is_arrived,
            "is_off_route": self.is_off_route,
            "bearing": round(self.bearing, 1)
        }


class TurnByTurnNavigator:
    """
    Real-time Turn-by-Turn Navigation Engine.
    Tracks user position relative to route steps, computes distance thresholds,
    detects APPROACH / TURN_NOW / ARRIVED / OFF_ROUTE events, and manages voice announcements.
    """

    def __init__(
        self,
        route: Optional[Route] = None,
        destination_name: str = "Destination",
        approach_threshold_meters: float = 60.0,
        turn_now_threshold_meters: float = 20.0,
        arrival_threshold_meters: float = 20.0,
        off_route_threshold_meters: float = 75.0
    ):
        self.route: Optional[Route] = None
        self.destination_name: str = destination_name
        self.approach_threshold_meters: float = approach_threshold_meters
        self.turn_now_threshold_meters: float = turn_now_threshold_meters
        self.arrival_threshold_meters: float = arrival_threshold_meters
        self.off_route_threshold_meters: float = off_route_threshold_meters

        self.current_step_index: int = 0
        self.current_location: Optional[Tuple[float, float]] = None
        self.is_active: bool = False
        self.is_arrived: bool = False
        self.is_off_route: bool = False
        self.off_route_counter: int = 0
        self.off_route_required_ticks: int = 2

        # Announcement state
        self.last_announced_step_index: Optional[int] = None
        self.last_announced_event: Optional[NavigationEvent] = None
        self.last_spoken_instruction: str = ""

        if route is not None:
            self.set_route(route, destination_name)

    def set_route(self, route: Route, destination_name: Optional[str] = None):
        """Set or update the active navigation route."""
        self.route = route
        if destination_name:
            self.destination_name = destination_name
        self.current_step_index = 0
        self.is_active = True
        self.is_arrived = False
        self.is_off_route = False
        self.off_route_counter = 0
        self.last_announced_step_index = None
        self.last_announced_event = None

        # Ensure route has at least one step fallback if empty
        if not self.route.steps:
            coords = self.route.decode_polyline()
            start_lat, start_lng = coords[0] if coords else (0.0, 0.0)
            end_lat, end_lng = coords[-1] if coords else (0.0, 0.0)
            fallback_step = RouteStep(
                instruction=f"Follow {self.route.summary} towards {self.destination_name}",
                distance_meters=self.route.distance_value,
                duration_seconds=self.route.duration_value,
                start_latitude=start_lat,
                start_longitude=start_lng,
                end_latitude=end_lat,
                end_longitude=end_lng
            )
            self.route.steps = [fallback_step]

    def stop(self):
        """Stop active navigation session."""
        self.is_active = False
        self.is_arrived = False
        self.is_off_route = False
        self.off_route_counter = 0

    def reset(self):
        """Reset navigation state completely."""
        self.route = None
        self.current_step_index = 0
        self.current_location = None
        self.is_active = False
        self.is_arrived = False
        self.is_off_route = False
        self.off_route_counter = 0
        self.last_announced_step_index = None
        self.last_announced_event = None
        self.last_spoken_instruction = ""

    def get_initial_instruction(self) -> str:
        """Return opening guidance instruction upon starting navigation."""
        if not self.route or not self.route.steps:
            return f"Head towards {self.destination_name}."
        first_step = self.route.steps[0]
        return first_step.instruction

    def get_current_instruction(self) -> str:
        """Return current turn-by-turn guidance instruction."""
        if self.is_arrived:
            return f"You have arrived at {self.destination_name}."
        if not self.route or not self.route.steps or self.current_step_index >= len(self.route.steps):
            return f"Head towards {self.destination_name}."
        step = self.route.steps[self.current_step_index]
        return step.instruction

    def _calculate_total_remaining_distance(self, lat: float, lng: float) -> float:
        """Sum distance from current position to step end plus all subsequent steps."""
        if not self.route or not self.route.steps:
            return 0.0
        if self.current_step_index >= len(self.route.steps):
            return 0.0

        curr_step = self.route.steps[self.current_step_index]
        dist = haversine_distance(lat, lng, curr_step.end_latitude, curr_step.end_longitude)

        for i in range(self.current_step_index + 1, len(self.route.steps)):
            dist += self.route.steps[i].distance_meters
        return dist

    def _get_min_distance_to_route(self, lat: float, lng: float) -> float:
        """Calculate minimum distance in meters to any segment of active route."""
        if not self.route or not self.route.steps:
            return 0.0

        min_dist = float("inf")
        step_range = range(
            max(0, self.current_step_index - 1),
            min(len(self.route.steps), self.current_step_index + 2)
        )
        for i in step_range:
            step = self.route.steps[i]
            d = point_to_segment_distance(
                lat, lng,
                step.start_latitude, step.start_longitude,
                step.end_latitude, step.end_longitude
            )
            min_dist = min(min_dist, d)

        coords = self.route.decode_polyline()
        if coords and len(coords) >= 2:
            for k in range(len(coords) - 1):
                p1 = coords[k]
                p2 = coords[k + 1]
                d = point_to_segment_distance(lat, lng, p1[0], p1[1], p2[0], p2[1])
                min_dist = min(min_dist, d)

        return min_dist

    def _check_off_route(self, lat: float, lng: float) -> bool:
        """Determine if current location deviates significantly from the route."""
        min_dist = self._get_min_distance_to_route(lat, lng)
        return min_dist > self.off_route_threshold_meters

    def update_location(self, latitude: float, longitude: float) -> NavigationUpdate:
        """
        Process GPS / simulated location update and return navigation status & event.
        """
        self.current_location = (latitude, longitude)

        if not self.is_active and not self.is_arrived or not self.route or not self.route.steps:
            return NavigationUpdate(
                event=NavigationEvent.ON_TRACK,
                step_index=0,
                total_steps=0,
                instruction="No active navigation.",
                distance_to_step_end=0.0,
                distance_remaining_total=0.0,
                should_announce=False,
                announcement_text="",
                is_arrived=False,
                is_off_route=False,
                bearing=0.0
            )

        if self.is_arrived:
            total_steps = len(self.route.steps) if self.route and self.route.steps else 0
            return NavigationUpdate(
                event=NavigationEvent.ARRIVED,
                step_index=max(0, total_steps - 1),
                total_steps=total_steps,
                instruction=f"You have arrived at {self.destination_name}.",
                distance_to_step_end=0.0,
                distance_remaining_total=0.0,
                should_announce=False,
                announcement_text="",
                is_arrived=True,
                is_off_route=False,
                bearing=0.0
            )

        steps = self.route.steps
        total_steps = len(steps)
        total_remaining = self._calculate_total_remaining_distance(latitude, longitude)
        curr_step = steps[self.current_step_index]
        current_bearing = calculate_bearing(
            latitude, longitude,
            curr_step.end_latitude, curr_step.end_longitude
        )

        # 1. Check Arrival at Destination
        dest_step = steps[-1]
        dist_to_destination = haversine_distance(
            latitude, longitude,
            dest_step.end_latitude, dest_step.end_longitude
        )

        if dist_to_destination <= self.arrival_threshold_meters or (
            self.current_step_index >= total_steps - 1 and dist_to_destination <= self.arrival_threshold_meters * 1.5
        ):
            self.is_arrived = True
            self.is_active = False
            self.is_off_route = False
            self.off_route_counter = 0

            should_announce = (self.last_announced_event != NavigationEvent.ARRIVED)
            if should_announce:
                self.last_announced_event = NavigationEvent.ARRIVED
                self.last_spoken_instruction = f"You have arrived at {self.destination_name}."

            return NavigationUpdate(
                event=NavigationEvent.ARRIVED,
                step_index=total_steps - 1,
                total_steps=total_steps,
                instruction=f"You have arrived at {self.destination_name}.",
                distance_to_step_end=0.0,
                distance_remaining_total=0.0,
                should_announce=should_announce,
                announcement_text=f"You have arrived at {self.destination_name}." if should_announce else "",
                is_arrived=True,
                is_off_route=False,
                bearing=current_bearing
            )

        # 2. Check Off-Route Deviation with temporal smoothing
        min_dist_route = self._get_min_distance_to_route(latitude, longitude)
        is_deviated = (min_dist_route > self.off_route_threshold_meters)

        if is_deviated:
            self.off_route_counter += 1
            # Immediate off-route if deviation is large (> 1.4x threshold) or persistent across >= 2 ticks
            if min_dist_route > self.off_route_threshold_meters * 1.4 or self.off_route_counter >= self.off_route_required_ticks:
                self.is_off_route = True
        else:
            self.off_route_counter = 0
            self.is_off_route = False

        if self.is_off_route:
            should_announce = (self.last_announced_event != NavigationEvent.OFF_ROUTE)
            if should_announce:
                self.last_announced_event = NavigationEvent.OFF_ROUTE

            return NavigationUpdate(
                event=NavigationEvent.OFF_ROUTE,
                step_index=self.current_step_index,
                total_steps=total_steps,
                instruction="Off route. Please return to the suggested path.",
                distance_to_step_end=0.0,
                distance_remaining_total=total_remaining,
                should_announce=should_announce,
                announcement_text="You appear to be off route. Please return to the suggested path." if should_announce else "",
                is_arrived=False,
                is_off_route=True,
                bearing=current_bearing
            )

        # 3. Active Step Progress & Transition Detection
        curr_step = steps[self.current_step_index]
        dist_to_step_end = haversine_distance(
            latitude, longitude,
            curr_step.end_latitude, curr_step.end_longitude
        )

        # Check if user has passed the active step and is closer to next step
        if self.current_step_index < total_steps - 1:
            next_step = steps[self.current_step_index + 1]
            dist_to_next_start = haversine_distance(
                latitude, longitude,
                next_step.start_latitude, next_step.start_longitude
            )
            dist_to_next_end = haversine_distance(
                latitude, longitude,
                next_step.end_latitude, next_step.end_longitude
            )

            # Step Completion check: near next step start or closer to next step body than current end
            if dist_to_step_end <= self.turn_now_threshold_meters or dist_to_next_start <= self.turn_now_threshold_meters:
                # Advance step
                self.current_step_index += 1
                curr_step = steps[self.current_step_index]
                dist_to_step_end = haversine_distance(
                    latitude, longitude,
                    curr_step.end_latitude, curr_step.end_longitude
                )

                # Announce TURN_NOW / Next instruction for newly transitioned step
                event = NavigationEvent.TURN_NOW
                should_announce = (
                    self.last_announced_step_index != self.current_step_index or
                    self.last_announced_event != NavigationEvent.TURN_NOW
                )
                if should_announce:
                    self.last_announced_step_index = self.current_step_index
                    self.last_announced_event = NavigationEvent.TURN_NOW
                    self.last_spoken_instruction = curr_step.instruction

                return NavigationUpdate(
                    event=event,
                    step_index=self.current_step_index,
                    total_steps=total_steps,
                    instruction=curr_step.instruction,
                    distance_to_step_end=dist_to_step_end,
                    distance_remaining_total=total_remaining,
                    should_announce=should_announce,
                    announcement_text=curr_step.instruction if should_announce else "",
                    is_arrived=False,
                    is_off_route=False,
                    bearing=current_bearing
                )

        # 4. Turn Now Proximity Check
        if dist_to_step_end <= self.turn_now_threshold_meters:
            event = NavigationEvent.TURN_NOW
            # If next step exists, announce next step action; otherwise announce current maneuver
            instruction = curr_step.instruction
            if self.current_step_index < total_steps - 1:
                next_step = steps[self.current_step_index + 1]
                instruction = next_step.instruction

            should_announce = (
                self.last_announced_step_index != self.current_step_index or
                self.last_announced_event != NavigationEvent.TURN_NOW
            )
            if should_announce:
                self.last_announced_step_index = self.current_step_index
                self.last_announced_event = NavigationEvent.TURN_NOW
                self.last_spoken_instruction = instruction

            return NavigationUpdate(
                event=event,
                step_index=self.current_step_index,
                total_steps=total_steps,
                instruction=instruction,
                distance_to_step_end=dist_to_step_end,
                distance_remaining_total=total_remaining,
                should_announce=should_announce,
                announcement_text=instruction if should_announce else "",
                is_arrived=False,
                is_off_route=False,
                bearing=current_bearing
            )

        # 5. Approach Warning Check
        if dist_to_step_end <= self.approach_threshold_meters:
            event = NavigationEvent.APPROACH
            target_inst = curr_step.instruction
            if self.current_step_index < total_steps - 1:
                target_inst = steps[self.current_step_index + 1].instruction

            dist_round = max(10, int(round(dist_to_step_end / 10.0) * 10))
            announcement = f"In {dist_round} meters, {target_inst}"

            should_announce = (
                self.last_announced_step_index != self.current_step_index or
                self.last_announced_event not in (NavigationEvent.APPROACH, NavigationEvent.TURN_NOW)
            )
            if should_announce:
                self.last_announced_step_index = self.current_step_index
                self.last_announced_event = NavigationEvent.APPROACH
                self.last_spoken_instruction = announcement

            return NavigationUpdate(
                event=event,
                step_index=self.current_step_index,
                total_steps=total_steps,
                instruction=target_inst,
                distance_to_step_end=dist_to_step_end,
                distance_remaining_total=total_remaining,
                should_announce=should_announce,
                announcement_text=announcement if should_announce else "",
                is_arrived=False,
                is_off_route=False,
                bearing=current_bearing
            )

        # 6. Normal On-Track Navigation
        event = NavigationEvent.ON_TRACK
        # Check initial start announcement
        should_announce = (self.last_announced_step_index is None)
        announcement = curr_step.instruction
        if should_announce:
            self.last_announced_step_index = self.current_step_index
            self.last_announced_event = NavigationEvent.ON_TRACK
            self.last_spoken_instruction = announcement

        return NavigationUpdate(
            event=event,
            step_index=self.current_step_index,
            total_steps=total_steps,
            instruction=curr_step.instruction,
            distance_to_step_end=dist_to_step_end,
            distance_remaining_total=total_remaining,
            should_announce=should_announce,
            announcement_text=announcement if should_announce else "",
            is_arrived=False,
            is_off_route=False,
            bearing=current_bearing
        )

