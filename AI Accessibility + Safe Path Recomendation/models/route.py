# AI Accessibility + Safe Path Recomendation/models/route.py
from typing import List, Optional, Tuple, Dict, Any
from models.route_step import RouteStep


class Route:

    def __init__(
        self,
        distance_text: str,
        distance_value: int,
        duration_text: str,
        duration_value: int,
        summary: str,
        polyline: str,
        steps: Optional[List[RouteStep]] = None
    ):
        self.distance_text = distance_text
        self.distance_value = distance_value

        self.duration_text = duration_text
        self.duration_value = duration_value

        self.summary = summary
        self.polyline = polyline
        self.steps: List[RouteStep] = list(steps) if steps is not None else []

    def decode_polyline(self) -> List[Tuple[float, float]]:
        """Decode Google Maps encoded polyline into a list of (latitude, longitude) tuples."""
        if not self.polyline:
            return []

        polyline_str = self.polyline
        index, lat, lng = 0, 0, 0
        coordinates = []
        length = len(polyline_str)

        while index < length:
            # Decode latitude difference
            shift, result = 0, 0
            while True:
                b = ord(polyline_str[index]) - 63
                index += 1
                result |= (b & 0x1F) << shift
                shift += 5
                if b < 0x20:
                    break
            dlat = ~(result >> 1) if (result & 1) else (result >> 1)
            lat += dlat

            # Decode longitude difference
            shift, result = 0, 0
            while True:
                b = ord(polyline_str[index]) - 63
                index += 1
                result |= (b & 0x1F) << shift
                shift += 5
                if b < 0x20:
                    break
            dlng = ~(result >> 1) if (result & 1) else (result >> 1)
            lng += dlng

            coordinates.append((lat / 1e5, lng / 1e5))

        return coordinates

    def get_sample_coordinates(self, max_samples: int = 3) -> List[Tuple[float, float]]:
        """Return representative sample (lat, lng) points along the route."""
        coords = self.decode_polyline()
        if not coords:
            return []
        if len(coords) <= max_samples:
            return coords

        step = max(1, len(coords) // max_samples)
        samples = [coords[i] for i in range(0, len(coords), step)]
        if coords[-1] not in samples:
            samples.append(coords[-1])
        return samples[:max_samples]

    def to_dict(self) -> Dict[str, Any]:
        """Convert route data into a dictionary representation."""
        return {
            "summary": self.summary,
            "distance_text": self.distance_text,
            "distance_value": self.distance_value,
            "duration_text": self.duration_text,
            "duration_value": self.duration_value,
            "polyline": self.polyline,
            "steps": [s.to_dict() for s in self.steps]
        }

    def display(self):
        print("---------------------------")
        print("Road      :", self.summary)
        print("Distance  :", self.distance_text)
        print("Duration  :", self.duration_text)
        print("Steps     :", len(self.steps))
        print("---------------------------")