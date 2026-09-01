# AI Accessibility + Safe Path Recomendation/location/location_provider.py
"""
SafeVision AI — Continuous Location Provider Abstraction.
Explicitly distinguishes between Physical Hardware GPS, Network/IP approximate location,
and Mock/Simulated location.
"""
from abc import ABC, abstractmethod
from enum import Enum
from typing import Optional, Callable, Dict, Any
from dataclasses import dataclass
import time


class LocationSource(str, Enum):
    GPS = "GPS"
    NETWORK = "NETWORK"
    MOCK = "MOCK"


@dataclass
class LocationData:
    latitude: Optional[float]
    longitude: Optional[float]
    source: LocationSource
    accuracy_meters: Optional[float]
    timestamp: float
    is_valid: bool = True
    error_message: Optional[str] = None

    @property
    def is_real_gps(self) -> bool:
        return self.source == LocationSource.GPS

    def to_dict(self) -> Dict[str, Any]:
        return {
            "latitude": self.latitude,
            "longitude": self.longitude,
            "source": self.source.value,
            "accuracy_meters": self.accuracy_meters,
            "timestamp": self.timestamp,
            "is_valid": self.is_valid,
            "is_real_gps": self.is_real_gps,
            "error_message": self.error_message
        }


class LocationProvider(ABC):
    """
    Abstract Base Class for continuous location tracking providers.
    """

    @abstractmethod
    def get_current_location(self) -> LocationData:
        """Fetch instantaneous coordinate reading."""
        pass

    @abstractmethod
    def start_tracking(self, callback: Callable[[LocationData], None], interval_seconds: float = 1.0) -> bool:
        """Start asynchronous location updates dispatching LocationData to callback."""
        pass

    @abstractmethod
    def stop_tracking(self) -> None:
        """Halt continuous location tracking worker."""
        pass

    @abstractmethod
    def is_real_gps_available(self) -> bool:
        """Check if true GNSS/hardware GPS receiver is online."""
        pass
