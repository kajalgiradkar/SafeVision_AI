import requests

from gps.gps_provider import GPSProvider


class RealGPS(GPSProvider):
    """Real GPS provider using IP-based geolocation services."""

    def __init__(self):
        self.services = [
            "https://ipapi.co/json/",
            "https://ipinfo.io/json",
            "https://geolocation-db.com/json/"
        ]

    def get_coordinates(self):
        for service_url in self.services:
            try:
                response = requests.get(service_url, timeout=10)
                response.raise_for_status()
                data = response.json()

                latitude = data.get("latitude") or data.get("lat")
                longitude = data.get("longitude") or data.get("lon")
                loc = data.get("loc")

                if loc and (latitude is None or longitude is None):
                    parts = loc.split(",")
                    if len(parts) == 2:
                        latitude, longitude = parts

                if latitude is not None and longitude is not None:
                    return float(latitude), float(longitude)
            except Exception as exc:
                print(f"RealGPS service {service_url} error: {exc}")
                continue

        print("RealGPS error: all geolocation services failed")
        return None, None
