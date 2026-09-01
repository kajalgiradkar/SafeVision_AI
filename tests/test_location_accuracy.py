# tests/test_location_accuracy.py
"""
Unit tests for LocationProvider abstraction, LocationSource tagging, and accuracy representation.
"""
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAV_DIR = ROOT / "AI Accessibility + Safe Path Recomendation"
for p in (str(ROOT), str(NAV_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from location.location_provider import LocationProvider, LocationSource, LocationData
from location.location_tracker import LocationTracker


class TestLocationProviderAbstraction(unittest.TestCase):
    def test_location_sources_enum(self):
        self.assertEqual(LocationSource.GPS.value, "GPS")
        self.assertEqual(LocationSource.NETWORK.value, "NETWORK")
        self.assertEqual(LocationSource.MOCK.value, "MOCK")

    def test_location_data_model(self):
        data = LocationData(
            latitude=21.1458,
            longitude=79.0882,
            source=LocationSource.MOCK,
            accuracy_meters=10.0,
            timestamp=time.time(),
            is_valid=True
        )
        self.assertFalse(data.is_real_gps)
        d = data.to_dict()
        self.assertEqual(d["source"], "MOCK")
        self.assertEqual(d["latitude"], 21.1458)
        self.assertEqual(d["longitude"], 79.0882)

    def test_location_data_real_gps(self):
        data = LocationData(
            latitude=21.1458,
            longitude=79.0882,
            source=LocationSource.GPS,
            accuracy_meters=3.5,
            timestamp=time.time(),
            is_valid=True
        )
        self.assertTrue(data.is_real_gps)
        self.assertEqual(data.source, LocationSource.GPS)

    def test_location_tracker_pc_reality_handling(self):
        tracker = LocationTracker()
        has_hw_gps = tracker.is_real_gps_available()
        reading = tracker.get_current_reading()
        if not has_hw_gps:
            self.assertFalse(reading.is_real_gps)
            self.assertIn(reading.provider_type.value, ("IP_GEOLOCATION", "MOCK_GPS"))



if __name__ == "__main__":
    unittest.main()
