
try:
    from .osm_service import OSMService
    from .accessibility_data import AccessibilityData
except ImportError:
    from osm_service import OSMService
    from accessibility_data import AccessibilityData


class AccessibilityAnalyzer:

    def __init__(self, osm_service=None):
        self.osm_service = osm_service if osm_service is not None else OSMService()

    def convert_osm_to_accessibility_data(self, osm_data):
        """Convert raw OSM response dictionary into a standardized AccessibilityData object."""
        if not osm_data or not isinstance(osm_data, dict):
            # API failure / network unavailable fallback: neutral values, not falsely claiming hazards or safety
            return AccessibilityData(
                footpath=False,
                crossing="none",
                crowd="low",
                construction=False,
                drain=False,
                traffic="medium"
            )

        elements = osm_data.get("elements", [])
        if len(elements) == 0:
            # Valid OSM response with 0 matching features: no explicit footpath/crossings found in OSM
            return AccessibilityData(
                footpath=False,
                crossing="none",
                crowd="low",
                construction=False,
                drain=False,
                traffic="low"
            )

        has_footpath = False
        crossing_status = "none"
        has_construction = False
        has_drain = False
        high_traffic = False
        medium_traffic = False
        amenity_count = 0

        for element in elements:
            tags = element.get("tags", {})
            highway = tags.get("highway", "")
            footway = tags.get("footway", "")
            sidewalk = tags.get("sidewalk", "")
            foot = tags.get("foot", "")

            # 1. Footpath detection
            if (
                highway in ("footway", "path", "pedestrian", "steps", "living_street")
                or footway == "sidewalk"
                or sidewalk in ("both", "left", "right", "yes")
                or foot in ("yes", "designated")
            ):
                has_footpath = True

            # 2. Road crossing safety
            crossing_tag = tags.get("crossing", "")
            if (
                crossing_tag in ("zebra", "traffic_signals", "marked", "pelican", "toucan")
                or tags.get("crossing_ref") in ("zebra", "pelican")
            ):
                crossing_status = "safe"
            elif (
                highway == "crossing"
                or crossing_tag in ("unmarked", "uncontrolled", "yes")
            ):
                if crossing_status != "safe":
                    crossing_status = "moderate"

            # 3. Construction zones
            if highway == "construction" or "construction" in tags or tags.get("building") == "construction":
                has_construction = True

            # 4. Open drains / waterways / potholes
            if tags.get("waterway") in ("drain", "ditch") or tags.get("barrier") == "ditch" or "hazard" in tags:
                has_drain = True

            # 5. Traffic levels
            if highway in ("motorway", "trunk", "primary"):
                high_traffic = True
            elif highway in ("secondary", "tertiary"):
                medium_traffic = True

            # 6. Crowd estimate via amenity/shop density
            if "amenity" in tags or "shop" in tags:
                amenity_count += 1

        if high_traffic:
            traffic_level = "high"
        elif medium_traffic:
            traffic_level = "medium"
        else:
            traffic_level = "low"

        if amenity_count >= 5:
            crowd_level = "high"
        elif amenity_count >= 2:
            crowd_level = "medium"
        else:
            crowd_level = "low"

        return AccessibilityData(
            footpath=has_footpath,
            crossing=crossing_status,
            crowd=crowd_level,
            construction=has_construction,
            drain=has_drain,
            traffic=traffic_level
        )

    def analyze(self, target, longitude=None, radius=150):
        """Analyze a Route object or (latitude, longitude) coordinates and return AccessibilityData."""
        # Handle numeric (lat, lng) arguments
        if isinstance(target, (int, float)) and longitude is not None:
            raw_osm = self.osm_service.find_nearby_features(target, longitude, radius=radius)
            return self.convert_osm_to_accessibility_data(raw_osm)

        # Handle Route object
        if hasattr(target, "get_sample_coordinates") or hasattr(target, "polyline"):
            sample_coords = []
            if hasattr(target, "get_sample_coordinates"):
                sample_coords = target.get_sample_coordinates(max_samples=2)
            elif hasattr(target, "decode_polyline"):
                coords = target.decode_polyline()
                if coords:
                    sample_coords = [coords[0], coords[-1]]

            if not sample_coords:
                # If route has no coordinates, return default safe baseline
                return self.convert_osm_to_accessibility_data({"elements": []})

            # Aggregate elements across sampled waypoints concurrently
            from concurrent.futures import ThreadPoolExecutor, as_completed
            all_elements = []
            with ThreadPoolExecutor(max_workers=len(sample_coords)) as executor:
                futures = {
                    executor.submit(self.osm_service.find_nearby_features, lat, lng, radius): (lat, lng)
                    for lat, lng in sample_coords
                }
                for f in as_completed(futures):
                    try:
                        raw_osm = f.result()
                        if raw_osm and "elements" in raw_osm:
                            all_elements.extend(raw_osm["elements"])
                    except Exception:
                        pass

            return self.convert_osm_to_accessibility_data({"elements": all_elements})

        # Fallback for unexpected types
        return self.convert_osm_to_accessibility_data(None)


if __name__ == "__main__":
    analyzer = AccessibilityAnalyzer()
    latitude = 21.1458
    longitude = 79.0882

    access_data = analyzer.analyze(latitude, longitude)
    print("\nAccessibility Analyzer")
    print("----------------------")
    print("Extracted Accessibility Data:", access_data.to_dict())