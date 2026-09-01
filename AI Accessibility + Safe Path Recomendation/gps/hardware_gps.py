# gps/hardware_gps.py
from typing import Tuple, Optional
# pyrefly: ignore [missing-import]
from gps.gps_provider import GPSProvider, LocationProviderType


class HardwareGPS(GPSProvider):
    """
    Hardware GPS Provider:
    Attempts to read from physical GNSS / GPS hardware (e.g. Windows Location API, serial NMEA GPS receiver).
    Gracefully returns (None, None) when no physical GPS hardware is connected or available.
    """
    provider_type: LocationProviderType = LocationProviderType.REAL_GPS

    def __init__(self, serial_port: Optional[str] = None, baud_rate: int = 9600):
        self.serial_port = serial_port
        self.baud_rate = baud_rate
        self._is_hardware_detected: bool = False

    def is_hardware_available(self) -> bool:
        """Check if physical GPS hardware device is detected."""
        return self._is_hardware_detected

    def get_coordinates(self) -> Tuple[Optional[float], Optional[float]]:
        """
        Probe for physical hardware GPS coordinates.
        Returns (None, None) if hardware is not detected/configured.
        """
        # In a standard PC or desktop environment without connected GNSS receiver,
        # return (None, None) cleanly without errors.
        if not self._is_hardware_detected:
            return None, None

        # Placeholder for serial NMEA or Windows Location driver hook if configured
        return None, None
