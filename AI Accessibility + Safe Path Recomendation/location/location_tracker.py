# location/location_tracker.py
import time
import threading
from dataclasses import dataclass
from typing import Optional, Callable, Tuple
from enum import Enum

from gps.gps_provider import LocationProviderType, GPSProvider
from gps.hardware_gps import HardwareGPS
from gps.real_gps import RealGPS
from gps.ip_geolocation import IPGeolocationProvider
from gps.mock_gps import MockGPS


@dataclass
class LocationReading:
    latitude: Optional[float]
    longitude: Optional[float]
    accuracy: str
    provider_type: LocationProviderType
    timestamp: float
    is_stale: bool = False
    is_real_gps: bool = False
    error: Optional[str] = None

    @property
    def is_valid(self) -> bool:
        return self.latitude is not None and self.longitude is not None and not self.is_stale

    def to_dict(self) -> dict:
        return {
            "latitude": self.latitude,
            "longitude": self.longitude,
            "accuracy": self.accuracy,
            "provider_type": self.provider_type.value if hasattr(self.provider_type, "value") else str(self.provider_type),
            "timestamp": self.timestamp,
            "is_stale": self.is_stale,
            "is_real_gps": self.is_real_gps,
            "is_valid": self.is_valid,
            "error": self.error
        }


class LocationTracker:
    """
    Continuous Location Tracking Abstraction.
    Supports real hardware GNSS/GPS, detects stale or unavailable coordinates,
    and runs a single background worker thread for non-blocking navigation.
    """

    def __init__(
        self,
        hardware_gps: Optional[GPSProvider] = None,
        ip_geolocation: Optional[IPGeolocationProvider] = None,
        mock_gps: Optional[MockGPS] = None,
        stale_timeout_seconds: float = 15.0,
        allow_fallback: bool = True
    ):
        self.hardware_gps = hardware_gps or RealGPS()
        self.ip_geolocation = ip_geolocation or IPGeolocationProvider()
        self.mock_gps = mock_gps or MockGPS()
        self.stale_timeout_seconds = stale_timeout_seconds
        self.allow_fallback = allow_fallback

        self._last_reading: Optional[LocationReading] = None
        self._is_tracking: bool = False
        self._worker_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._tracker_lock = threading.Lock()
        self._callback: Optional[Callable[[LocationReading], None]] = None

    @property
    def is_tracking(self) -> bool:
        return self._is_tracking

    def is_real_gps_available(self) -> bool:
        """Check if true physical GNSS/GPS hardware is present and returning fixes."""
        try:
            if hasattr(self.hardware_gps, "is_hardware_available"):
                return bool(self.hardware_gps.is_hardware_available())
            lat, lng = self.hardware_gps.get_coordinates()
            return lat is not None and lng is not None
        except Exception:
            return False

    def get_current_reading(self) -> LocationReading:
        """
        Fetch a single instantaneous location reading.
        Accurately tags the provider type without pretending IP/Mock is live hardware GPS.
        """
        now = time.time()

        # 1. Tier 1: Real Hardware GPS
        try:
            h_lat, h_lng = self.hardware_gps.get_coordinates()
            if h_lat is not None and h_lng is not None:
                reading = LocationReading(
                    latitude=float(h_lat),
                    longitude=float(h_lng),
                    accuracy="high",
                    provider_type=LocationProviderType.REAL_GPS,
                    timestamp=now,
                    is_stale=False,
                    is_real_gps=True
                )
                self._last_reading = reading
                return reading
        except Exception as exc:
            pass

        # If fallback is disabled and real GPS is unavailable, return cleanly
        if not self.allow_fallback:
            return LocationReading(
                latitude=None,
                longitude=None,
                accuracy="unavailable",
                provider_type=LocationProviderType.REAL_GPS,
                timestamp=now,
                is_stale=True,
                is_real_gps=False,
                error="Hardware GPS unavailable"
            )

        # 2. Tier 2: IP Geolocation (clearly tagged as IP_GEOLOCATION)
        try:
            ip_lat, ip_lng = self.ip_geolocation.get_coordinates()
            if ip_lat is not None and ip_lng is not None:
                reading = LocationReading(
                    latitude=float(ip_lat),
                    longitude=float(ip_lng),
                    accuracy="approximate_network",
                    provider_type=LocationProviderType.IP_GEOLOCATION,
                    timestamp=now,
                    is_stale=False,
                    is_real_gps=False
                )
                self._last_reading = reading
                return reading
        except Exception:
            pass

        # 3. Tier 3: Mock GPS (clearly tagged as MOCK_GPS)
        try:
            m_lat, m_lng = self.mock_gps.get_coordinates()
            if m_lat is not None and m_lng is not None:
                reading = LocationReading(
                    latitude=float(m_lat),
                    longitude=float(m_lng),
                    accuracy="demo_mock",
                    provider_type=LocationProviderType.MOCK_GPS,
                    timestamp=now,
                    is_stale=False,
                    is_real_gps=False
                )
                self._last_reading = reading
                return reading
        except Exception:
            pass

        # Location entirely unavailable
        return LocationReading(
            latitude=None,
            longitude=None,
            accuracy="unavailable",
            provider_type=LocationProviderType.MOCK_GPS,
            timestamp=now,
            is_stale=True,
            is_real_gps=False,
            error="All location providers unavailable"
        )

    def is_stale(self) -> bool:
        """Check if last received reading is older than stale threshold."""
        if not self._last_reading:
            return True
        return (time.time() - self._last_reading.timestamp) > self.stale_timeout_seconds

    def start_tracking(
        self,
        callback: Callable[[LocationReading], None],
        interval_seconds: float = 1.0
    ) -> bool:
        """
        Start continuous location updates in a background thread.
        Thread-safe: Prevents multiple concurrent tracking workers from starting.
        """
        with self._tracker_lock:
            if self._is_tracking:
                # Prevent duplicate background workers
                return False

            self._callback = callback
            self._stop_event.clear()
            self._is_tracking = True

            self._worker_thread = threading.Thread(
                target=self._tracking_loop,
                args=(interval_seconds,),
                name="SafeVision-LocationTracker-Worker",
                daemon=True
            )
            self._worker_thread.start()
            return True

    def stop_tracking(self):
        """Cleanly stop background tracking worker."""
        with self._tracker_lock:
            if not self._is_tracking:
                return

            self._stop_event.set()
            self._is_tracking = False

        if self._worker_thread and self._worker_thread.is_alive():
            self._worker_thread.join(timeout=2.0)
        self._worker_thread = None

    def _tracking_loop(self, interval_seconds: float):
        """Internal background polling loop dispatching coordinates to callback."""
        while not self._stop_event.is_set():
            try:
                reading = self.get_current_reading()
                if self._callback:
                    self._callback(reading)
            except Exception as exc:
                err_reading = LocationReading(
                    latitude=None,
                    longitude=None,
                    accuracy="error",
                    provider_type=LocationProviderType.MOCK_GPS,
                    timestamp=time.time(),
                    is_stale=True,
                    is_real_gps=False,
                    error=str(exc)
                )
                if self._callback:
                    self._callback(err_reading)

            self._stop_event.wait(timeout=interval_seconds)
