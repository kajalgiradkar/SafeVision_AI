# gps/real_gps.py
from typing import Tuple, Optional
from gps.gps_provider import GPSProvider, LocationProviderType
from gps.hardware_gps import HardwareGPS


class RealGPS(GPSProvider):
    """
    Real GPS provider representing actual physical GNSS / GPS hardware.
    Delegates to HardwareGPS and returns (None, None) if physical GPS hardware is not present.
    """
    provider_type: LocationProviderType = LocationProviderType.REAL_GPS

    def __init__(self, serial_port: Optional[str] = None, baud_rate: int = 9600):
        self._hardware = HardwareGPS(serial_port=serial_port, baud_rate=baud_rate)

    def is_hardware_available(self) -> bool:
        return self._hardware.is_hardware_available()

    def get_coordinates(self) -> Tuple[Optional[float], Optional[float]]:
        return self._hardware.get_coordinates()
