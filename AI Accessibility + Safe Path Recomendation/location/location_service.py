import requests


class LocationService:

    def __init__(self):
        self.latitude = None
        self.longitude = None

    def set_location(self, latitude, longitude):

        self.latitude = latitude
        self.longitude = longitude

    def get_location(self):
        """Return (latitude, longitude).

        If a location wasn't set explicitly, attempt to resolve public IP
        geolocation via ipinfo.io as a best-effort fallback.
        """

        if self.latitude is not None and self.longitude is not None:
            return self.latitude, self.longitude

        try:
            resp = requests.get("https://ipinfo.io/json", timeout=5)
            if resp.status_code == 200:
                data = resp.json()
                loc = data.get("loc")
                if loc:
                    lat_str, lon_str = loc.split(",")
                    lat = float(lat_str)
                    lon = float(lon_str)
                    self.latitude, self.longitude = lat, lon
                    return lat, lon
        except Exception:
            # network errors, missing package, or parsing issues fall through
            pass

        return None, None