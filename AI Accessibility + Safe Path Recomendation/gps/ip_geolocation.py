# gps/ip_geolocation.py
import time
from typing import Tuple, Optional, Dict
import requests

from gps.gps_provider import GPSProvider, LocationProviderType


class IPGeolocationProvider(GPSProvider):
    """
    IP-based Geolocation Provider:
    Provides approximate network-based coordinates.
    Includes timeouts, silent HTTP 429 rate limit backoff per service, fallback across providers, and TTL caching.
    """
    provider_type: LocationProviderType = LocationProviderType.IP_GEOLOCATION

    def __init__(self, cache_ttl_seconds: int = 300, request_timeout: float = 3.0, cooldown_seconds: int = 60):
        self.services = [
            "https://ipapi.co/json/",
            "https://ipinfo.io/json",
            "https://geolocation-db.com/json/"
        ]
        self.cache_ttl_seconds = cache_ttl_seconds
        self.request_timeout = request_timeout
        self.cooldown_seconds = cooldown_seconds

        self._cached_coords: Optional[Tuple[float, float]] = None
        self._cached_time: float = 0.0
        self._service_cooldowns: Dict[str, float] = {}
        self._global_cooldown_until: float = 0.0

    def get_coordinates(self) -> Tuple[Optional[float], Optional[float]]:
        now = time.time()

        # 1. Check TTL cache
        if self._cached_coords is not None and (now - self._cached_time) < self.cache_ttl_seconds:
            return self._cached_coords

        # 2. Check if all services in global cooldown
        if now < self._global_cooldown_until:
            return None, None

        headers = {
            "User-Agent": "SafeVisionAI/1.0"
        }

        all_rate_limited = True

        for service_url in self.services:
            # Check per-service cooldown
            cooldown_until = self._service_cooldowns.get(service_url, 0.0)
            if now < cooldown_until:
                continue

            all_rate_limited = False

            try:
                response = requests.get(service_url, headers=headers, timeout=self.request_timeout)
                if response.status_code == 429:
                    # HTTP 429 rate limit encountered: mark this service in cooldown silently and try next service
                    self._service_cooldowns[service_url] = time.time() + self.cooldown_seconds
                    continue

                if not response.ok:
                    continue

                data = response.json()
                latitude = data.get("latitude") or data.get("lat")
                longitude = data.get("longitude") or data.get("lon")
                loc = data.get("loc")

                if loc and (latitude is None or longitude is None):
                    parts = loc.split(",")
                    if len(parts) == 2:
                        latitude, longitude = parts[0].strip(), parts[1].strip()

                if latitude is not None and longitude is not None:
                    coords = (float(latitude), float(longitude))
                    self._cached_coords = coords
                    self._cached_time = time.time()
                    return coords

            except Exception:
                continue

        if all_rate_limited:
            self._global_cooldown_until = time.time() + self.cooldown_seconds

        return None, None

    def clear_cache(self):
        """Reset cached coordinates and rate limit cooldowns."""
        self._cached_coords = None
        self._cached_time = 0.0
        self._service_cooldowns.clear()
        self._global_cooldown_until = 0.0
