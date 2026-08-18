
try:
    from .osm_service import OSMService
except ImportError:
    from osm_service import OSMService


class AccessibilityAnalyzer:

    def __init__(self):

        self.osm_service = OSMService()

    def analyze(self, latitude, longitude):

        osm_data = self.osm_service.find_nearby_features(
            latitude,
            longitude
        )

        return osm_data


if __name__ == "__main__":
    analyzer = AccessibilityAnalyzer()
    latitude = 21.1458
    longitude = 79.0882

    data = analyzer.analyze(latitude, longitude)

    if data:
        print("\nAccessibility Analyzer")
        print("----------------------")
        print("Features found:", len(data.get("elements", [])))

        for element in data.get("elements", []):
            tags = element.get("tags", {})

            if tags.get("highway") == "footway":
                print("Footpath detected")
            elif tags.get("highway") == "path":
                print("Path detected")
            elif tags.get("footway") == "sidewalk":
                print("Sidewalk detected")
            elif tags.get("highway") == "crossing":
                print("Pedestrian crossing detected")
    else:
        print("No OSM data available.")