# models/location.py
from typing import Optional, Dict, Any


class Location:
    def __init__(
        self,
        latitude: Optional[float],
        longitude: Optional[float],
        address: str = "Unknown",
        provider: str = "MOCK_GPS",
        is_demo: bool = False,
        accuracy: str = "approximate",
        status: str = "success"
    ):
        self.latitude = latitude
        self.longitude = longitude
        self.address = address
        self.provider = provider
        self.is_demo = is_demo
        self.accuracy = accuracy
        self.status = status

    def to_dict(self) -> Dict[str, Any]:
        return {
            "latitude": self.latitude,
            "longitude": self.longitude,
            "address": self.address,
            "provider": self.provider,
            "is_demo": self.is_demo,
            "accuracy": self.accuracy,
            "status": self.status
        }

    def display(self):
        print("\n========== Current Location ==========")
        print(f"Place      : {self.address}")
        print(f"Latitude   : {self.latitude}")
        print(f"Longitude  : {self.longitude}")
        print(f"Provider   : {self.provider}")
        if self.is_demo:
            print("Mode       : DEMO / TEST LOCATION")
        print("======================================")