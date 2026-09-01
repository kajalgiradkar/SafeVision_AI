import time
from typing import Optional, Tuple, Dict, Any
import requests

from config import GOOGLE_MAPS_GEOCODING_API_KEY


class GeocoderService:
    # Class-level in-memory cache with TTL (24 hours)
    _address_cache: Dict[Tuple[float, float], Tuple[str, float]] = {}
    _coord_cache: Dict[str, Tuple[Tuple[Optional[float], Optional[float], Optional[str]], float]] = {}
    CACHE_TTL_SECONDS: float = 86400.0  # 24 hours

    def __init__(self, timeout_seconds: float = 5.0):
        self.timeout_seconds = timeout_seconds

    def get_address(self, latitude: float, longitude: float) -> str:
        # Check cache with coordinate rounding (~11m precision)
        cache_key = (round(float(latitude), 4), round(float(longitude), 4))
        now = time.time()
        if cache_key in self._address_cache:
            addr, cached_at = self._address_cache[cache_key]
            if now - cached_at < self.CACHE_TTL_SECONDS:
                return addr

        if not GOOGLE_MAPS_GEOCODING_API_KEY:
            try:
                url = "https://nominatim.openstreetmap.org/reverse"
                headers = {"User-Agent": "SafeVisionAI/1.0"}
                params = {"lat": latitude, "lon": longitude, "format": "jsonv2"}
                response = requests.get(url, params=params, headers=headers, timeout=self.timeout_seconds)
                if response.status_code == 200:
                    data = response.json()
                    addr = data.get("display_name", "Unknown Location")
                    self._address_cache[cache_key] = (addr, now)
                    return addr
            except Exception:
                pass
            return "Unknown Location"

        url = "https://maps.googleapis.com/maps/api/geocode/json"
        params = {
            "latlng": f"{latitude},{longitude}",
            "key": GOOGLE_MAPS_GEOCODING_API_KEY
        }

        try:
            response = requests.get(url, params=params, timeout=self.timeout_seconds)
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "OK" and data.get("results"):
                    resolved = data["results"][0]["formatted_address"]
                    self._address_cache[cache_key] = (resolved, now)
                    return resolved
        except (requests.RequestException, ValueError, KeyError):
            pass

        return "Unknown Location"

    def get_coordinates(self, address: str) -> Tuple[Optional[float], Optional[float], Optional[str]]:
        if not address or not address.strip():
            return None, None, None

        cache_key = address.strip().lower()
        now = time.time()
        if cache_key in self._coord_cache:
            coords, cached_at = self._coord_cache[cache_key]
            if now - cached_at < self.CACHE_TTL_SECONDS:
                return coords

        if not GOOGLE_MAPS_GEOCODING_API_KEY:
            try:
                url = "https://nominatim.openstreetmap.org/search"
                headers = {"User-Agent": "SafeVisionAI/1.0"}
                params = {"q": address, "format": "json", "limit": 1}
                response = requests.get(url, params=params, headers=headers, timeout=self.timeout_seconds)
                if response.status_code == 200 and response.json():
                    item = response.json()[0]
                    coords = (float(item["lat"]), float(item["lon"]), item.get("display_name", address))
                    self._coord_cache[cache_key] = (coords, now)
                    return coords
            except Exception:
                pass
            return None, None, None

        url = "https://maps.googleapis.com/maps/api/geocode/json"
        params = {
            "address": address,
            "key": GOOGLE_MAPS_GEOCODING_API_KEY
        }

        try:
            response = requests.get(url, params=params, timeout=self.timeout_seconds)
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "OK" and len(data.get("results", [])) > 0:
                    result = data["results"][0]
                    location = result["geometry"]["location"]
                    formatted_address = result.get("formatted_address", address)
                    coords = (float(location["lat"]), float(location["lng"]), formatted_address)
                    self._coord_cache[cache_key] = (coords, now)
                    return coords
        except (requests.RequestException, ValueError, KeyError):
            pass

        return None, None, None

