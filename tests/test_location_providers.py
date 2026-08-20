# tests/test_location_providers.py
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
import requests

ROOT = Path(__file__).resolve().parents[1]
NAV_ROOT = ROOT / "AI Accessibility + Safe Path Recomendation"
for p in (str(ROOT), str(NAV_ROOT)):
    if p in sys.path:
        sys.path.remove(p)
    sys.path.insert(0, p)

from gps.gps_provider import LocationProviderType
from gps.hardware_gps import HardwareGPS
from gps.real_gps import RealGPS
from gps.ip_geolocation import IPGeolocationProvider
from gps.mock_gps import MockGPS
from location.location_service import LocationService
from models.location import Location
from multilingual.language_config import SupportedLanguage
from multilingual.response_localizer import ResponseLocalizer
from emergency.emergency_service import EmergencyService
from emergency.emergency_event import EmergencyStatus, EmergencyLocation
from accessibility.osm_service import OSMService


class TestLocationProviders(unittest.TestCase):
    def test_hardware_gps_unavailable(self):
        """Hardware GPS without detected hardware returns (None, None) gracefully."""
        hw = HardwareGPS()
        self.assertFalse(hw.is_hardware_available())
        lat, lng = hw.get_coordinates()
        self.assertIsNone(lat)
        self.assertIsNone(lng)
        self.assertEqual(hw.provider_type, LocationProviderType.REAL_GPS)

    def test_real_gps_delegation(self):
        """RealGPS delegates to HardwareGPS and reports REAL_GPS type."""
        real = RealGPS()
        self.assertEqual(real.provider_type, LocationProviderType.REAL_GPS)
        lat, lng = real.get_coordinates()
        self.assertIsNone(lat)
        self.assertIsNone(lng)

    @patch("requests.get")
    def test_ip_geolocation_success(self, mock_get):
        """IP Geolocation returns coordinates when service succeeds and caches result."""
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"latitude": 20.9333, "longitude": 77.7500}
        mock_get.return_value = mock_resp

        ip_prov = IPGeolocationProvider(cache_ttl_seconds=300)
        lat, lng = ip_prov.get_coordinates()
        self.assertEqual(lat, 20.9333)
        self.assertEqual(lng, 77.7500)
        self.assertEqual(ip_prov.provider_type, LocationProviderType.IP_GEOLOCATION)

        # Second call should use cache and not make another HTTP request
        mock_get.reset_mock()
        lat2, lng2 = ip_prov.get_coordinates()
        self.assertEqual(lat2, 20.9333)
        self.assertEqual(lng2, 77.7500)
        mock_get.assert_not_called()

    @patch("requests.get")
    def test_ip_geolocation_429_handling(self, mock_get):
        """HTTP 429 immediately enters cooldown without infinite loops."""
        mock_resp = MagicMock()
        mock_resp.status_code = 429
        mock_get.return_value = mock_resp

        ip_prov = IPGeolocationProvider(cooldown_seconds=60)
        lat, lng = ip_prov.get_coordinates()
        self.assertIsNone(lat)
        self.assertIsNone(lng)

        # Immediate follow-up should be blocked by cooldown without making requests
        mock_get.reset_mock()
        lat2, lng2 = ip_prov.get_coordinates()
        self.assertIsNone(lat2)
        self.assertIsNone(lng2)
        mock_get.assert_not_called()

    @patch("requests.get")
    def test_ip_geolocation_timeout_handling(self, mock_get):
        """Timeout in IP geolocation services is caught and returns (None, None)."""
        mock_get.side_effect = requests.exceptions.Timeout("Connection timed out")

        ip_prov = IPGeolocationProvider()
        lat, lng = ip_prov.get_coordinates()
        self.assertIsNone(lat)
        self.assertIsNone(lng)

    def test_mock_gps_configurable(self):
        """MockGPS returns configured demo coordinates."""
        mock = MockGPS(default_latitude=21.1458, default_longitude=79.0882)
        self.assertEqual(mock.provider_type, LocationProviderType.MOCK_GPS)
        self.assertEqual(mock.get_coordinates(), (21.1458, 79.0882))

        mock.set_coordinates(18.5204, 73.8567)
        self.assertEqual(mock.get_coordinates(), (18.5204, 73.8567))


class TestLocationServiceFallback(unittest.TestCase):
    def test_fallback_chain_to_mock_gps(self):
        """When hardware GPS and IP geolocation are unavailable, falls back to MockGPS."""
        mock_hw = MagicMock()
        mock_hw.get_coordinates.return_value = (None, None)

        mock_ip = MagicMock()
        mock_ip.get_coordinates.return_value = (None, None)

        mock_mock = MockGPS(default_latitude=21.1458, default_longitude=79.0882)

        mock_geo = MagicMock()
        mock_geo.get_address.return_value = "Sitabuldi, Nagpur, Maharashtra"

        loc_service = LocationService(
            hardware_gps=mock_hw,
            ip_geolocation=mock_ip,
            mock_gps=mock_mock,
            geocoder=mock_geo
        )

        loc = loc_service.resolve_current_location()
        self.assertEqual(loc.latitude, 21.1458)
        self.assertEqual(loc.longitude, 79.0882)
        self.assertEqual(loc.provider, "MOCK_GPS")
        self.assertTrue(loc.is_demo)
        self.assertEqual(loc.accuracy, "demo")
        self.assertEqual(loc.address, "Sitabuldi, Nagpur, Maharashtra")

    def test_fallback_chain_uses_ip_geolocation(self):
        """When hardware GPS is unavailable but IP is available, uses IP_GEOLOCATION."""
        mock_hw = MagicMock()
        mock_hw.get_coordinates.return_value = (None, None)

        mock_ip = MagicMock()
        mock_ip.get_coordinates.return_value = (20.9333, 77.7500)

        mock_mock = MockGPS()
        mock_geo = MagicMock()
        mock_geo.get_address.return_value = "Amravati, Maharashtra"

        loc_service = LocationService(
            hardware_gps=mock_hw,
            ip_geolocation=mock_ip,
            mock_gps=mock_mock,
            geocoder=mock_geo
        )

        loc = loc_service.resolve_current_location()
        self.assertEqual(loc.latitude, 20.9333)
        self.assertEqual(loc.longitude, 77.7500)
        self.assertEqual(loc.provider, "IP_GEOLOCATION")
        self.assertFalse(loc.is_demo)
        self.assertEqual(loc.accuracy, "network")

    def test_fallback_chain_uses_hardware_gps(self):
        """When hardware GPS is available, uses REAL_GPS."""
        mock_hw = MagicMock()
        mock_hw.get_coordinates.return_value = (19.0760, 72.8777)

        mock_ip = MagicMock()
        mock_mock = MockGPS()
        mock_geo = MagicMock()
        mock_geo.get_address.return_value = "Mumbai, Maharashtra"

        loc_service = LocationService(
            hardware_gps=mock_hw,
            ip_geolocation=mock_ip,
            mock_gps=mock_mock,
            geocoder=mock_geo
        )

        loc = loc_service.resolve_current_location()
        self.assertEqual(loc.latitude, 19.0760)
        self.assertEqual(loc.longitude, 72.8777)
        self.assertEqual(loc.provider, "REAL_GPS")
        self.assertFalse(loc.is_demo)
        self.assertEqual(loc.accuracy, "high")
        mock_ip.get_coordinates.assert_not_called()


class TestLocationVoiceLocalization(unittest.TestCase):
    def test_real_gps_voice_responses(self):
        msg_en = ResponseLocalizer.localize_location("Nagpur Station", SupportedLanguage.ENGLISH, provider="REAL_GPS")
        self.assertEqual(msg_en, "Your current GPS location is Nagpur Station.")

        msg_hi = ResponseLocalizer.localize_location("नागपुर स्टेशन", SupportedLanguage.HINDI, provider="REAL_GPS")
        self.assertEqual(msg_hi, "आपकी वर्तमान जीपीएस लोकेशन नागपुर स्टेशन है।")

        msg_mr = ResponseLocalizer.localize_location("नागपूर स्टेशन", SupportedLanguage.MARATHI, provider="REAL_GPS")
        self.assertEqual(msg_mr, "आपले सध्याचे जीपीएस स्थान नागपूर स्टेशन आहे.")

    def test_ip_geolocation_voice_responses(self):
        msg_en = ResponseLocalizer.localize_location("Amravati", SupportedLanguage.ENGLISH, provider="IP_GEOLOCATION")
        self.assertEqual(msg_en, "I could not access your GPS. Your approximate network location is Amravati.")

        msg_hi = ResponseLocalizer.localize_location("अमरावती", SupportedLanguage.HINDI, provider="IP_GEOLOCATION")
        self.assertEqual(msg_hi, "जीपीएस उपलब्ध नहीं है। आपकी अनुमानित नेटवर्क लोकेशन अमरावती है।")

        msg_mr = ResponseLocalizer.localize_location("अमरावती", SupportedLanguage.MARATHI, provider="IP_GEOLOCATION")
        self.assertEqual(msg_mr, "जीपीएस उपलब्ध नाही. आपले अंदाजे नेटवर्क स्थान अमरावती आहे.")

    def test_mock_gps_voice_responses(self):
        msg_en = ResponseLocalizer.localize_location("Sitabuldi", SupportedLanguage.ENGLISH, provider="MOCK_GPS")
        self.assertEqual(msg_en, "GPS is unavailable. Demo location is being used: Sitabuldi.")

        msg_hi = ResponseLocalizer.localize_location("सीताबर्डी", SupportedLanguage.HINDI, provider="MOCK_GPS")
        self.assertEqual(msg_hi, "जीपीएस उपलब्ध नहीं है। डेमो लोकेशन का उपयोग किया जा रहा है: सीताबर्डी।")

        msg_mr = ResponseLocalizer.localize_location("सीताबर्डी", SupportedLanguage.MARATHI, provider="MOCK_GPS")
        self.assertEqual(msg_mr, "जीपीएस उपलब्ध नाही. डेमो स्थानाचा वापर केला जात आहे: सीताबर्डी.")

    def test_unavailable_location_voice_responses(self):
        msg_en = ResponseLocalizer.localize_location(None, SupportedLanguage.ENGLISH)
        self.assertEqual(msg_en, "Current location is unavailable.")


class TestEmergencySOSLocationProviderHandling(unittest.TestCase):
    def test_sos_with_mock_gps_tags_demo(self):
        mock_gps = MockGPS()
        mock_geo = MagicMock()
        mock_geo.get_address.return_value = "Demo Center"

        service = EmergencyService(gps_provider=mock_gps, geocoder=mock_geo)
        event = service.activate(require_confirmation=False)

        self.assertTrue(event.location.is_demo)
        self.assertEqual(event.location.provider, "MOCK_GPS")
        self.assertIn("[DEMO / TEST LOCATION - MOCK GPS]", event.dispatch_log[0]["message_payload"]["location"])

    def test_sos_with_ip_geolocation_tags_network(self):
        mock_ip = MagicMock()
        mock_ip.get_coordinates.return_value = (20.9333, 77.75)
        mock_ip.provider_type = LocationProviderType.IP_GEOLOCATION
        mock_geo = MagicMock()
        mock_geo.get_address.return_value = "Amravati City"

        service = EmergencyService(gps_provider=mock_ip, geocoder=mock_geo)
        event = service.activate(require_confirmation=False)

        self.assertFalse(event.location.is_demo)
        self.assertEqual(event.location.provider, "IP_GEOLOCATION")
        self.assertIn("[APPROXIMATE NETWORK LOCATION]", event.dispatch_log[0]["message_payload"]["location"])

    def test_sos_with_unavailable_location(self):
        mock_fail = MagicMock()
        mock_fail.get_coordinates.return_value = (None, None)
        mock_fail.provider_type = LocationProviderType.REAL_GPS

        service = EmergencyService(gps_provider=mock_fail)
        event = service.activate(require_confirmation=False)

        self.assertFalse(event.location.is_available)
        self.assertIn("Location Unavailable", event.dispatch_log[0]["message_payload"]["location"])


class TestOSMOverpassHandling(unittest.TestCase):
    @patch("requests.post")
    def test_overpass_504_retry_and_fallback(self, mock_post):
        """OSM Overpass 504 retries boundedly and returns None gracefully if all attempts fail."""
        mock_resp_504 = MagicMock()
        mock_resp_504.ok = False
        mock_resp_504.status_code = 504
        mock_post.return_value = mock_resp_504

        osm = OSMService()
        res = osm.find_nearby_features(21.1458, 79.0882, max_retries=2, timeout=2)
        self.assertIsNone(res)
        # 2 servers x 2 retries = 4 calls total
        self.assertEqual(mock_post.call_count, 4)


if __name__ == "__main__":
    unittest.main()
