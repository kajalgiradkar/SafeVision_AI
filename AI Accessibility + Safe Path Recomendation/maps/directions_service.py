import html
import re
import time
from typing import List, Optional, Dict, Any, Tuple
import requests

from config import GOOGLE_MAPS_DIRECTIONS_API_KEY
from config import DIRECTIONS_URL

from models.route import Route
from models.route_step import RouteStep


def clean_html_instruction(raw_html: Optional[str]) -> str:
    """
    Remove HTML tags and formatting entities from Google Directions step instructions.
    Example:
        "<b>Turn right</b> onto <b>Wardha Road</b>" -> "Turn right onto Wardha Road"
    """
    if not raw_html:
        return ""
    # Replace line break and block tag boundaries with space to prevent joined words
    text = re.sub(r'<\s*(br|div|p)[^>]*>', ' ', raw_html, flags=re.IGNORECASE)
    # Remove remaining HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    # Unescape HTML entities (e.g. &amp;, &quot;, &#39;, &lt;, &gt;)
    text = html.unescape(text)
    # Normalize multiple whitespace characters into a single space
    text = re.sub(r'\s+', ' ', text).strip()
    return text


class DirectionsService:

    @staticmethod
    def clean_html_instruction(raw_html: Optional[str]) -> str:
        """Static accessor for HTML instruction cleaning."""
        return clean_html_instruction(raw_html)

    def parse_step(self, step_data: Dict[str, Any]) -> RouteStep:
        """Parse raw Google Directions step JSON into a RouteStep model object."""
        raw_inst = step_data.get("html_instructions", "")
        cleaned_inst = clean_html_instruction(raw_inst)

        # Distance
        dist_val = 0
        if isinstance(step_data.get("distance"), dict):
            dist_val = int(step_data["distance"].get("value", 0))
        elif isinstance(step_data.get("distance"), (int, float)):
            dist_val = int(step_data["distance"])

        # Duration
        dur_val = 0
        if isinstance(step_data.get("duration"), dict):
            dur_val = int(step_data["duration"].get("value", 0))
        elif isinstance(step_data.get("duration"), (int, float)):
            dur_val = int(step_data["duration"])

        # Start location coordinates
        start_loc = step_data.get("start_location", {})
        start_lat = float(start_loc.get("lat", 0.0))
        start_lng = float(start_loc.get("lng", 0.0))

        # End location coordinates
        end_loc = step_data.get("end_location", {})
        end_lat = float(end_loc.get("lat", 0.0))
        end_lng = float(end_loc.get("lng", 0.0))

        maneuver = step_data.get("maneuver")

        # Step polyline
        poly = None
        if isinstance(step_data.get("polyline"), dict):
            poly = step_data["polyline"].get("points")
        elif isinstance(step_data.get("polyline"), str):
            poly = step_data["polyline"]

        return RouteStep(
            instruction=cleaned_inst,
            distance_meters=dist_val,
            duration_seconds=dur_val,
            start_latitude=start_lat,
            start_longitude=start_lng,
            end_latitude=end_lat,
            end_longitude=end_lng,
            maneuver=maneuver,
            polyline=poly
        )

    _routes_cache: Dict[Tuple[str, str, str], Tuple[List[Route], float]] = {}
    CACHE_TTL_SECONDS: float = 3600.0

    def __init__(self, timeout_seconds: float = 8.0):
        self.timeout_seconds = timeout_seconds

    def get_routes(
        self,
        latitude: float,
        longitude: float,
        destination: str,
        mode: str = "walking"
    ) -> List[Route]:

        origin = f"{latitude},{longitude}"

        # Coordinate rounding for origin caching (~11m)
        origin_key = f"{round(float(latitude), 4)},{round(float(longitude), 4)}"
        cache_key = (origin_key, destination.strip().lower(), mode)
        now = time.time()
        if cache_key in self._routes_cache:
            cached_routes, cached_at = self._routes_cache[cache_key]
            if now - cached_at < self.CACHE_TTL_SECONDS:
                return cached_routes

        params = {
            "origin": origin,
            "destination": destination,
            "alternatives": "true",
            "mode": mode,
            "key": GOOGLE_MAPS_DIRECTIONS_API_KEY
        }

        if not GOOGLE_MAPS_DIRECTIONS_API_KEY:
            print("Google Maps Directions API key is missing or invalid.")
            print("Set GOOGLE_MAPS_DIRECTIONS_API_KEY in your environment or .env file.")
            return []

        try:
            response = requests.get(
                DIRECTIONS_URL,
                params=params,
                timeout=self.timeout_seconds
            )
            data = response.json()
        except (requests.RequestException, ValueError) as exc:
            print(f"Directions API network error: {exc}")
            return []

        routes = []

        if data.get("status") != "OK":
            print("Directions API Error:", data.get("status"))
            print("Error message:", data.get("error_message"))
            return routes

        for item in data.get("routes", []):
            legs = item.get("legs", [])
            if not legs:
                continue

            leg = legs[0]

            steps = []
            for step_data in leg.get("steps", []):
                step_obj = self.parse_step(step_data)
                steps.append(step_obj)

            route = Route(
                distance_text=leg.get("distance", {}).get("text", ""),
                distance_value=leg.get("distance", {}).get("value", 0),
                duration_text=leg.get("duration", {}).get("text", ""),
                duration_value=leg.get("duration", {}).get("value", 0),
                summary=item.get("summary", "Unknown"),
                polyline=item.get("overview_polyline", {}).get("points", ""),
                steps=steps
            )

            routes.append(route)

        return routes