# gps/gps_provider.py
from enum import Enum
from typing import Tuple, Optional


class LocationProviderType(str, Enum):
    REAL_GPS = "REAL_GPS"
    IP_GEOLOCATION = "IP_GEOLOCATION"
    MOCK_GPS = "MOCK_GPS"


class GPSProvider:
    provider_type: LocationProviderType = LocationProviderType.MOCK_GPS

    def get_coordinates(self) -> Tuple[Optional[float], Optional[float]]:
        raise NotImplementedError