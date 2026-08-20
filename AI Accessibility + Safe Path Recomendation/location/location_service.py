# location/location_service.py
from typing import Optional, Tuple
from models.location import Location
from gps.gps_provider import LocationProviderType
from gps.hardware_gps import HardwareGPS
from gps.ip_geolocation import IPGeolocationProvider
from gps.mock_gps import MockGPS
from location.geocoder_service import GeocoderService


class LocationService:
    def __init__(
        self,
        hardware_gps: Optional[HardwareGPS] = None,
        ip_geolocation: Optional[IPGeolocationProvider] = None,
        mock_gps: Optional[MockGPS] = None,
        geocoder: Optional[GeocoderService] = None
    ):
        self.hardware_gps = hardware_gps or HardwareGPS()
        self.ip_geolocation = ip_geolocation or IPGeolocationProvider()
        self.mock_gps = mock_gps or MockGPS()
        self.geocoder = geocoder or GeocoderService()
        self.location: Optional[Location] = None

    def resolve_current_location(self) -> Location:
        """
        Safe multi-tier location fallback:
        1. REAL_GPS (Physical GNSS Hardware)
        2. IP_GEOLOCATION (Network IP with 429/Timeout protection)
        3. MOCK_GPS (Demo coordinates fallback)
        """
        lat, lng = None, None
        provider = LocationProviderType.MOCK_GPS.value
        is_demo = True
        accuracy = "demo"

        # Tier 1: Real Hardware GPS
        try:
            h_lat, h_lng = self.hardware_gps.get_coordinates()
            if h_lat is not None and h_lng is not None:
                lat, lng = float(h_lat), float(h_lng)
                provider = LocationProviderType.REAL_GPS.value
                is_demo = False
                accuracy = "high"
        except Exception:
            pass

        # Tier 2: IP Geolocation (if Hardware GPS not available)
        if lat is None or lng is None:
            try:
                ip_lat, ip_lng = self.ip_geolocation.get_coordinates()
                if ip_lat is not None and ip_lng is not None:
                    lat, lng = float(ip_lat), float(ip_lng)
                    provider = LocationProviderType.IP_GEOLOCATION.value
                    is_demo = False
                    accuracy = "network"
            except Exception:
                pass

        # Tier 3: Mock GPS / Configured Demo Location
        if lat is None or lng is None:
            try:
                m_lat, m_lng = self.mock_gps.get_coordinates()
                if m_lat is not None and m_lng is not None:
                    lat, lng = float(m_lat), float(m_lng)
                    provider = LocationProviderType.MOCK_GPS.value
                    is_demo = True
                    accuracy = "demo"
            except Exception:
                pass

        # Reverse geocode if coordinates were determined
        address = "Unknown Location"
        if lat is not None and lng is not None:
            try:
                addr = self.geocoder.get_address(lat, lng)
                if addr:
                    address = addr
            except Exception:
                address = f"Latitude {lat}, Longitude {lng}"

        self.location = Location(
            latitude=lat,
            longitude=lng,
            address=address,
            provider=provider,
            is_demo=is_demo,
            accuracy=accuracy,
            status="success" if lat is not None else "unavailable"
        )
        return self.location

    def update_location(
        self,
        latitude: Optional[float],
        longitude: Optional[float],
        address: str = "Unknown",
        provider: str = "MOCK_GPS",
        is_demo: bool = False,
        accuracy: str = "approximate"
    ):
        self.location = Location(
            latitude=latitude,
            longitude=longitude,
            address=address,
            provider=provider,
            is_demo=is_demo,
            accuracy=accuracy,
            status="success" if latitude is not None else "unavailable"
        )

    def get_location(self) -> Optional[Location]:
        if self.location is None:
            return self.resolve_current_location()
        return self.location