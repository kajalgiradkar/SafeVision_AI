# tests/test_realtime_navigation_phase3.py
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
import time

ROOT = Path(__file__).resolve().parents[1]
NAV_DIR = ROOT / "AI Accessibility + Safe Path Recomendation"
for p in (str(ROOT), str(NAV_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from location.location_tracker import LocationTracker, LocationReading
from gps.gps_provider import LocationProviderType
from voice.orchestrator import SafeVisionOrchestrator, AssistantState
from voice.output_manager import VoiceOutputManager
from multilingual.language_config import SupportedLanguage
from multilingual.response_localizer import ResponseLocalizer
from models.route import Route
from models.route_step import RouteStep
from navigation.turn_by_turn_navigator import NavigationEvent


class TestLocationTrackerPhase3(unittest.TestCase):
    def test_location_reading_structure(self):
        reading = LocationReading(
            latitude=21.1458,
            longitude=79.0882,
            accuracy="high",
            provider_type=LocationProviderType.REAL_GPS,
            timestamp=time.time(),
            is_real_gps=True
        )
        self.assertTrue(reading.is_valid)
        self.assertTrue(reading.is_real_gps)
        d = reading.to_dict()
        self.assertEqual(d["provider_type"], "REAL_GPS")
        self.assertEqual(d["latitude"], 21.1458)

    def test_real_gps_available_and_used(self):
        mock_hw = MagicMock()
        mock_hw.get_coordinates.return_value = (21.1458, 79.0882)
        mock_hw.is_hardware_available.return_value = True

        tracker = LocationTracker(hardware_gps=mock_hw)
        self.assertTrue(tracker.is_real_gps_available())

        reading = tracker.get_current_reading()
        self.assertEqual(reading.provider_type, LocationProviderType.REAL_GPS)
        self.assertTrue(reading.is_real_gps)
        self.assertEqual(reading.latitude, 21.1458)

    def test_hardware_gps_unavailable_fallback_tagging(self):
        mock_hw = MagicMock()
        mock_hw.get_coordinates.return_value = (None, None)
        mock_hw.is_hardware_available.return_value = False

        mock_ip = MagicMock()
        mock_ip.get_coordinates.return_value = (21.1500, 79.0900)

        tracker = LocationTracker(hardware_gps=mock_hw, ip_geolocation=mock_ip, allow_fallback=True)
        self.assertFalse(tracker.is_real_gps_available())

        reading = tracker.get_current_reading()
        self.assertEqual(reading.provider_type, LocationProviderType.IP_GEOLOCATION)
        self.assertFalse(reading.is_real_gps)  # Must never fake IP as real GPS

    def test_stale_gps_detection(self):
        tracker = LocationTracker(stale_timeout_seconds=0.1)
        reading = LocationReading(
            latitude=21.1458,
            longitude=79.0882,
            accuracy="high",
            provider_type=LocationProviderType.REAL_GPS,
            timestamp=time.time() - 1.0,
            is_real_gps=True
        )
        tracker._last_reading = reading
        self.assertTrue(tracker.is_stale())

    def test_single_tracking_worker_prevention(self):
        mock_hw = MagicMock()
        mock_hw.get_coordinates.return_value = (21.1458, 79.0882)
        tracker = LocationTracker(hardware_gps=mock_hw)

        cb = MagicMock()
        started1 = tracker.start_tracking(cb, interval_seconds=0.1)
        self.assertTrue(started1)
        self.assertTrue(tracker.is_tracking)

        # Attempting to start second worker must fail
        started2 = tracker.start_tracking(cb, interval_seconds=0.1)
        self.assertFalse(started2)

        tracker.stop_tracking()
        self.assertFalse(tracker.is_tracking)


class TestConciseVoiceInstructionCleaning(unittest.TestCase):
    def test_instruction_cleaner_strips_pass_by_and_dest(self):
        raw = "Exit the roundabout onto Ganesh Tekdi Rd/Tekdi Rd Pass by Nasik kumar sinday (on the right) Destination will be on the right"
        cleaned = ResponseLocalizer.clean_navigation_instruction(raw)
        self.assertNotIn("Pass by", cleaned)
        self.assertNotIn("Destination will be", cleaned)
        self.assertEqual(cleaned, "Exit the roundabout onto Ganesh Tekdi Rd")

    def test_multilingual_approach_and_turn_now(self):
        en_app = ResponseLocalizer.localize_navigation_approach(50, "Turn right onto Wardha Road", SupportedLanguage.ENGLISH)
        self.assertIn("50", en_app)
        self.assertIn("Wardha Road", en_app)

        hi_app = ResponseLocalizer.localize_navigation_approach(50, "वर्धा रोड पर दाईं ओर मुड़ें", SupportedLanguage.HINDI)
        self.assertIn("50", hi_app)
        self.assertIn("वर्धा रोड", hi_app)

        mr_app = ResponseLocalizer.localize_navigation_approach(50, "वर्धा रोडवर उजवीकडे वळा", SupportedLanguage.MARATHI)
        self.assertIn("50", mr_app)
        self.assertIn("वर्धा रोडवर", mr_app)

    def test_multilingual_arrival_clean(self):
        en_arr = ResponseLocalizer.localize_navigation_arrived("Nagpur Railway Station, Sitabuldi, Nagpur", SupportedLanguage.ENGLISH)
        self.assertEqual(en_arr, "You have arrived at Nagpur Railway Station.")

        hi_arr = ResponseLocalizer.localize_navigation_arrived("नागपुर रेलवे स्टेशन, सीताबर्डी, नागपुर", SupportedLanguage.HINDI)
        self.assertEqual(hi_arr, "आप नागपुर रेलवे स्टेशन पहुँच गए हैं।")

        mr_arr = ResponseLocalizer.localize_navigation_arrived("नागपूर रेल्वे स्टेशन, सीताबर्डी, नागपूर", SupportedLanguage.MARATHI)
        self.assertEqual(mr_arr, "आपण नागपूर रेल्वे स्टेशन येथे पोहोचला आहात.")


class TestOrchestratorRealtimeNavigationPhase3(unittest.TestCase):
    def setUp(self):
        self.speak_patcher = patch.object(VoiceOutputManager, "speak", return_value=True)
        self.mock_speak = self.speak_patcher.start()

        self.mock_hw = MagicMock()
        self.mock_hw.get_coordinates.return_value = (21.1450, 79.0880)
        self.mock_hw.is_hardware_available.return_value = True
        self.tracker = LocationTracker(hardware_gps=self.mock_hw)

        from emergency.emergency_service import EmergencyService
        from emergency.emergency_event import EmergencyLocation
        self.mock_emergency = EmergencyService()
        self.mock_emergency._get_current_location = MagicMock(return_value=EmergencyLocation(
            latitude=21.1450, longitude=79.0880, address="Sitabuldi, Nagpur", is_available=True
        ))

        self.orchestrator = SafeVisionOrchestrator(
            emergency_service=self.mock_emergency,
            location_tracker=self.tracker,
            default_language=SupportedLanguage.ENGLISH
        )

    def tearDown(self):
        self.speak_patcher.stop()

    def _setup_active_route(self):
        step1 = RouteStep(
            instruction="Head north on Wardha Road",
            distance_meters=100,
            duration_seconds=60,
            start_latitude=21.1450,
            start_longitude=79.0880,
            end_latitude=21.1460,
            end_longitude=79.0880
        )
        step2 = RouteStep(
            instruction="Turn right at Station Square",
            distance_meters=100,
            duration_seconds=60,
            start_latitude=21.1460,
            start_longitude=79.0880,
            end_latitude=21.1460,
            end_longitude=79.0890
        )
        route = Route(
            distance_text="200 m",
            distance_value=200,
            duration_text="2 mins",
            duration_value=120,
            summary="Wardha Road",
            polyline="",
            steps=[step1, step2]
        )
        self.orchestrator.nav_service.navigator.set_route(route, destination_name="Nagpur Station")
        self.orchestrator.nav_service._active = True
        self.orchestrator.nav_service._active_route = route
        self.orchestrator.state = AssistantState.NAVIGATING
        self.orchestrator._current_destination = "Nagpur Station"

    def test_background_worker_start_stop_lifecycle(self):
        self._setup_active_route()
        started = self.orchestrator.start_background_navigation(interval_seconds=0.1)
        self.assertTrue(started)
        self.assertTrue(self.tracker.is_tracking)

        # Duplicate start prevention
        self.assertFalse(self.orchestrator.start_background_navigation())

        self.orchestrator.stop_background_navigation()
        self.assertFalse(self.tracker.is_tracking)

    def test_commands_during_navigation_do_not_terminate_session(self):
        self._setup_active_route()
        self.orchestrator.start_background_navigation(interval_seconds=0.1)

        # Where am I? query
        loc_res = self.orchestrator.handle_text_command("Where am I?")
        self.assertEqual(loc_res["status"], "location")
        self.assertEqual(self.orchestrator.state, AssistantState.NAVIGATING)
        self.assertTrue(self.tracker.is_tracking)

        # Repeat query
        rep_res = self.orchestrator.handle_text_command("Repeat")
        self.assertEqual(rep_res["status"], "repeated")
        self.assertEqual(self.orchestrator.state, AssistantState.NAVIGATING)

        # Explicit Stop query terminates session & worker
        stop_res = self.orchestrator.handle_text_command("Stop navigation")
        self.assertEqual(stop_res["status"], "stopped")
        self.assertEqual(self.orchestrator.state, AssistantState.IDLE)
        self.assertFalse(self.tracker.is_tracking)

    def test_language_switch_during_navigation(self):
        self._setup_active_route()

        # Switch language to Hindi
        res = self.orchestrator.handle_text_command("हिंदी में बोलो")
        self.assertEqual(res["status"], "language_switched")
        self.assertEqual(self.orchestrator.current_language, SupportedLanguage.HINDI)
        self.assertEqual(self.orchestrator.state, AssistantState.NAVIGATING)

        # Location query should now answer in Hindi
        loc_res = self.orchestrator.handle_text_command("मैं कहाँ हूँ?")
        self.assertEqual(loc_res["status"], "location")
        self.assertIn("नेविगेट कर रहे हैं", loc_res["message"])

        # Switch to Marathi
        self.orchestrator.handle_text_command("मराठीत बोला")
        self.assertEqual(self.orchestrator.current_language, SupportedLanguage.MARATHI)
        self.assertEqual(self.orchestrator.state, AssistantState.NAVIGATING)

        loc_res_mr = self.orchestrator.handle_text_command("मी कुठे आहे?")
        self.assertEqual(loc_res_mr["status"], "location")
        self.assertIn("नेव्हिगेट करत आहे", loc_res_mr["message"])

    def test_approach_and_turn_now_threshold_events(self):
        self._setup_active_route()

        # Initial point on step 1 (40m from step 1 end at 21.1460, 79.0880)
        # 21.1456 is ~44m from 21.1460 -> triggers APPROACH
        app_res = self.orchestrator.process_navigation_location(21.1456, 79.0880)
        self.assertEqual(app_res["status"], "navigating")
        self.assertEqual(app_res["update"]["event"], "APPROACH")

        # Proximity <= 20m from step end -> triggers TURN_NOW
        turn_res = self.orchestrator.process_navigation_location(21.14595, 79.0880)
        self.assertEqual(turn_res["status"], "navigating")
        self.assertEqual(turn_res["update"]["event"], "TURN_NOW")

    def test_off_route_and_automatic_rerouting(self):
        self._setup_active_route()

        # Mock reroute in nav_service
        mock_reroute_response = MagicMock()
        self.orchestrator.nav_service.reroute = MagicMock(return_value=mock_reroute_response)

        # Far away point (deviating > 100m)
        off_res = self.orchestrator.process_navigation_location(21.1550, 79.0990)
        self.assertEqual(off_res["status"], "off_route")
        self.orchestrator.nav_service.reroute.assert_called_once_with(21.1550, 79.0990)

    def test_arrival_triggers_clean_stop(self):
        self._setup_active_route()
        self.orchestrator.start_background_navigation(interval_seconds=0.1)

        # Move to exact final destination (21.1460, 79.0890)
        arr_res = self.orchestrator.process_navigation_location(21.1460, 79.0890)
        self.assertEqual(arr_res["status"], "arrived")
        self.assertEqual(self.orchestrator.state, AssistantState.IDLE)
        self.assertFalse(self.tracker.is_tracking)


if __name__ == "__main__":
    unittest.main()
