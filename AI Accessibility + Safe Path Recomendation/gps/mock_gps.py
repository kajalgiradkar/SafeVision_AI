# gps/mock_gps.py
from typing import Tuple, Optional
from gps.gps_provider import GPSProvider, LocationProviderType


class MockGPS(GPSProvider):
    """
    Mock GPS provider for development, testing, and offline demo environments.
    """
    provider_type: LocationProviderType = LocationProviderType.MOCK_GPS

    def __init__(self, default_latitude: float = 21.1458, default_longitude: float = 79.0882):
        self.latitude = default_latitude
        self.longitude = default_longitude

    def set_coordinates(self, latitude: float, longitude: float):
        """Update configured mock/demo coordinates."""
        self.latitude = latitude
        self.longitude = longitude

    def get_coordinates(self) -> Tuple[Optional[float], Optional[float]]:
        return (
            float(self.latitude),
            float(self.longitude)
        )