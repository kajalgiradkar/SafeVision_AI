# tests/test_turn_by_turn_navigation.py
import sys
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

ROOT = Path(__file__).resolve().parents[1]
NAV_DIR = ROOT / "AI Accessibility + Safe Path Recomendation"
for p in (str(ROOT), str(NAV_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from models.route import Route
from models.route_step import RouteStep
from navigation.turn_by_turn_navigator import (
    TurnByTurnNavigator,
    NavigationEvent,
    NavigationUpdate,
    haversine_distance,
    point_to_segment_distance,
)
from navigation.navigation_simulator import NavigationSimulator, interpolate_points
from voice.orchestrator import SafeVisionOrchestrator, AssistantState
from voice.output_manager import VoiceOutputManager
from emergency.emergency_service import EmergencyService
from emergency.emergency_event import EmergencyLocation
from multilingual.language_config import SupportedLanguage
from multilingual.response_localizer import ResponseLocalizer


class TestHaversineAndGeometry(unittest.TestCase):
    def test_haversine_same_point(self):
        dist = haversine_distance(21.1458, 79.0882, 21.1458, 79.0882)
        self.assertAlmostEqual(dist, 0.0, places=2)

    def test_haversine_known_distance(self):
        # Coordinates ~111 meters apart in latitude (0.001 deg lat ~ 111.19 m)
        dist = haversine_distance(21.1450, 79.0880, 21.1460, 79.0880)
        self.assertTrue(110.0 <= dist <= 112.5)

    def test_point_to_segment_distance_on_segment(self):
        # Point directly on the line between A and B
        p_lat, p_lng = 21.1455, 79.0880
        a_lat, a_lng = 21.1450, 79.0880
        b_lat, b_lng = 21.1460, 79.0880
        d = point_to_segment_distance(p_lat, p_lng, a_lat, a_lng, b_lat, b_lng)
        self.assertAlmostEqual(d, 0.0, places=1)

    def test_point_to_segment_distance_perpendicular(self):
        # Point shifted sideways by ~0.001 deg longitude
        p_lat, p_lng = 21.1455, 79.0890
        a_lat, a_lng = 21.1450, 79.0880
        b_lat, b_lng = 21.1460, 79.0880
        d = point_to_segment_distance(p_lat, p_lng, a_lat, a_lng, b_lat, b_lng)
        self.assertTrue(90.0 <= d <= 115.0)


class TestTurnByTurnNavigator(unittest.TestCase):
    def setUp(self):
        # 3-step test route: (21.145, 79.088) -> (21.148, 79.088) -> (21.148, 79.094) -> (21.152, 79.094)
        self.step1 = RouteStep(
            instruction="Head north on Wardha Road",
            distance_meters=330,
            duration_seconds=240,
            start_latitude=21.1450,
            start_longitude=79.0880,
            end_latitude=21.1480,
            end_longitude=79.0880,
            maneuver="straight"
        )
        self.step2 = RouteStep(
            instruction="Turn right onto Station Road",
            distance_meters=620,
            duration_seconds=450,
            start_latitude=21.1480,
            start_longitude=79.0880,
            end_latitude=21.1480,
            end_longitude=79.0940,
            maneuver="turn-right"
        )
        self.step3 = RouteStep(
            instruction="Turn left onto Railway Approach",
            distance_meters=440,
            duration_seconds=300,
            start_latitude=21.1480,
            start_longitude=79.0940,
            end_latitude=21.1520,
            end_longitude=79.0940,
            maneuver="turn-left"
        )
        self.route = Route(
            distance_text="1.4 km",
            distance_value=1390,
            duration_text="17 mins",
            duration_value=990,
            summary="Wardha Rd and Station Rd",
            polyline="",
            steps=[self.step1, self.step2, self.step3]
        )
        self.navigator = TurnByTurnNavigator(
            route=self.route,
            destination_name="Nagpur Railway Station",
            approach_threshold_meters=60.0,
            turn_now_threshold_meters=20.0,
            arrival_threshold_meters=20.0,
            off_route_threshold_meters=75.0
        )

    def test_initial_state_and_start_instruction(self):
        self.assertTrue(self.navigator.is_active)
        self.assertEqual(self.navigator.current_step_index, 0)
        self.assertEqual(self.navigator.get_initial_instruction(), "Head north on Wardha Road")

    def test_on_track_and_initial_announcement(self):
        # At start of step 1
        update = self.navigator.update_location(21.1450, 79.0880)
        self.assertEqual(update.event, NavigationEvent.ON_TRACK)
        self.assertEqual(update.step_index, 0)
        self.assertTrue(update.should_announce)
        self.assertEqual(update.instruction, "Head north on Wardha Road")

    def test_duplicate_announcement_prevention(self):
        # First update triggers initial announcement
        up1 = self.navigator.update_location(21.1450, 79.0880)
        self.assertTrue(up1.should_announce)

        # Small movement along same step should NOT re-announce ON_TRACK
        up2 = self.navigator.update_location(21.1455, 79.0880)
        self.assertEqual(up2.event, NavigationEvent.ON_TRACK)
        self.assertFalse(up2.should_announce)

    def test_approach_warning(self):
        # Move to within ~40 meters of step 1 end (21.1480, 79.0880)
        # 0.00035 deg ~ 39 meters
        up = self.navigator.update_location(21.14765, 79.0880)
        self.assertEqual(up.event, NavigationEvent.APPROACH)
        self.assertTrue(up.should_announce)
        self.assertIn("meters", up.announcement_text)
        self.assertIn("Turn right onto Station Road", up.announcement_text)

    def test_turn_now_warning_and_step_transition(self):
        # Move to within 10 meters of junction (21.1480, 79.0880)
        up = self.navigator.update_location(21.14795, 79.0880)
        self.assertIn(up.event, (NavigationEvent.TURN_NOW, NavigationEvent.APPROACH))

        # Advance onto step 2
        up2 = self.navigator.update_location(21.1480, 79.0890)
        self.assertEqual(self.navigator.current_step_index, 1)
        self.assertEqual(up2.instruction, "Turn right onto Station Road")

    def test_arrival_detection(self):
        # Move to final destination (21.1520, 79.0940)
        up = self.navigator.update_location(21.1520, 79.0940)
        self.assertEqual(up.event, NavigationEvent.ARRIVED)
        self.assertTrue(up.is_arrived)
        self.assertFalse(self.navigator.is_active)
        self.assertIn("arrived", up.instruction.lower())

    def test_off_route_detection(self):
        # Move ~500m east away from route
        up = self.navigator.update_location(21.1450, 79.0950)
        self.assertEqual(up.event, NavigationEvent.OFF_ROUTE)
        self.assertTrue(up.is_off_route)
        self.assertTrue(up.should_announce)
        self.assertIn("off route", up.announcement_text.lower())

    def test_stop_and_reset(self):
        self.navigator.stop()
        self.assertFalse(self.navigator.is_active)
        self.navigator.reset()
        self.assertEqual(self.navigator.current_step_index, 0)
        self.assertIsNone(self.navigator.route)


class TestNavigationSimulator(unittest.TestCase):
    def setUp(self):
        self.step1 = RouteStep(
            instruction="Walk north",
            distance_meters=100,
            duration_seconds=75,
            start_latitude=21.1450,
            start_longitude=79.0880,
            end_latitude=21.1460,
            end_longitude=79.0880
        )
        self.step2 = RouteStep(
            instruction="Walk east to station",
            distance_meters=100,
            duration_seconds=75,
            start_latitude=21.1460,
            start_longitude=79.0880,
            end_latitude=21.1460,
            end_longitude=79.0890
        )
        self.route = Route(
            distance_text="200 m",
            distance_value=200,
            duration_text="2 mins",
            duration_value=150,
            summary="Station Way",
            polyline="",
            steps=[self.step1, self.step2]
        )

    def test_simulator_waypoint_generation(self):
        sim = NavigationSimulator(route=self.route, step_interval_meters=15.0)
        total = sim.get_total_waypoints()
        self.assertGreater(total, 5)

    def test_simulator_ticks_to_completion(self):
        sim = NavigationSimulator(route=self.route, step_interval_meters=15.0, destination_name="Nagpur Station")
        updates = sim.run_all()
        self.assertGreater(len(updates), 0)
        last_update = updates[-1]
        self.assertTrue(last_update.is_arrived)
        self.assertEqual(last_update.event, NavigationEvent.ARRIVED)

    def test_interpolate_points(self):
        p1 = (21.1450, 79.0880)
        p2 = (21.1460, 79.0880)  # ~111m
        pts = interpolate_points(p1, p2, step_meters=20.0)
        self.assertGreaterEqual(len(pts), 5)
        self.assertEqual(pts[0], p1)
        self.assertEqual(pts[-1], p2)


class TestMultilingualTurnByTurnOrchestrator(unittest.TestCase):
    def setUp(self):
        self.mock_tts = MagicMock()
        self.out_mgr = VoiceOutputManager(tts_engine=self.mock_tts)
        self.out_mgr._phrase_timestamps.clear()
        self.mock_emergency = EmergencyService()
        self.mock_emergency._get_current_location = MagicMock(return_value=EmergencyLocation(
            latitude=21.1458, longitude=79.0882, address="Sitabuldi, Nagpur", is_available=True
        ))
        self.orchestrator = SafeVisionOrchestrator(
            output_manager=self.out_mgr,
            emergency_service=self.mock_emergency,
            default_language=SupportedLanguage.ENGLISH
        )

    @patch("backend.app.services.navigation_service.GeocoderService")
    @patch("backend.app.services.navigation_service.DirectionsService")
    @patch("backend.app.services.navigation_service.AccessibilityAnalyzer")
    @patch("backend.app.services.navigation_service.AccessibilityScoreEngine")
    def test_hindi_navigation_workflow_starts_active_session(
        self,
        mock_engine_cls,
        mock_analyzer_cls,
        mock_directions_cls,
        mock_geocoder_cls
    ):
        mock_geo = mock_geocoder_cls.return_value
        mock_geo.get_coordinates.return_value = (21.1500, 79.0900, "नागपुर रेलवे स्टेशन")
        mock_geo.get_address.return_value = "सीताबर्डी, नागपुर"

        step1 = RouteStep(
            instruction="वर्धा रोड पर उत्तर की ओर चलें",
            distance_meters=200,
            duration_seconds=150,
            start_latitude=21.1450,
            start_longitude=79.0880,
            end_latitude=21.1470,
            end_longitude=79.0880
        )
        route = Route(
            distance_text="200 m",
            distance_value=200,
            duration_text="2 mins",
            duration_value=150,
            summary="वर्धा रोड",
            polyline="",
            steps=[step1]
        )

        mock_dir = mock_directions_cls.return_value
        mock_dir.get_routes.return_value = [route]

        mock_analyzer = mock_analyzer_cls.return_value
        mock_access = MagicMock()
        mock_access.to_dict.return_value = {"footpath": 90}
        mock_analyzer.analyze.return_value = mock_access

        mock_engine = mock_engine_cls.return_value
        mock_engine.calculate.return_value = 85

        from backend.app.services.navigation_service import NavigationService
        self.orchestrator.nav_service = NavigationService()

        # Hindi Roman Command
        res = self.orchestrator.handle_text_command("Mujhe Nagpur Railway Station lekar chalo")
        self.assertEqual(res["status"], "navigating")
        self.assertEqual(self.orchestrator.state, AssistantState.NAVIGATING)
        self.assertEqual(self.orchestrator.current_language, SupportedLanguage.HINDI)

        # Location query during navigation
        loc_res = self.orchestrator.handle_text_command("Main kahan hoon?")
        self.assertEqual(loc_res["status"], "location")
        self.assertIn("नागपुर रेलवे स्टेशन", loc_res["message"])

        # Repeat command
        rep_res = self.orchestrator.handle_text_command("Dohrao")
        self.assertEqual(rep_res["status"], "repeated")

        # Location tick reaching destination
        tick_res = self.orchestrator.process_navigation_location(21.1470, 79.0880)
        self.assertEqual(tick_res["status"], "arrived")
        self.assertEqual(self.orchestrator.state, AssistantState.IDLE)

    @patch("backend.app.services.navigation_service.GeocoderService")
    @patch("backend.app.services.navigation_service.DirectionsService")
    @patch("backend.app.services.navigation_service.AccessibilityAnalyzer")
    @patch("backend.app.services.navigation_service.AccessibilityScoreEngine")
    def test_marathi_navigation_workflow_and_stop(
        self,
        mock_engine_cls,
        mock_analyzer_cls,
        mock_directions_cls,
        mock_geocoder_cls
    ):
        mock_geo = mock_geocoder_cls.return_value
        mock_geo.get_coordinates.return_value = (21.1500, 79.0900, "नागपूर रेल्वे स्टेशन")
        mock_geo.get_address.return_value = "सीताबर्डी, नागपूर"

        step1 = RouteStep(
            instruction="वर्धा रोडने पुढे जा",
            distance_meters=300,
            duration_seconds=200,
            start_latitude=21.1450,
            start_longitude=79.0880,
            end_latitude=21.1480,
            end_longitude=79.0880
        )
        route = Route(
            distance_text="300 m",
            distance_value=300,
            duration_text="3 mins",
            duration_value=200,
            summary="वर्धा रोड",
            polyline="",
            steps=[step1]
        )

        mock_dir = mock_directions_cls.return_value
        mock_dir.get_routes.return_value = [route]

        mock_analyzer = mock_analyzer_cls.return_value
        mock_access = MagicMock()
        mock_access.to_dict.return_value = {"footpath": 90}
        mock_analyzer.analyze.return_value = mock_access

        mock_engine = mock_engine_cls.return_value
        mock_engine.calculate.return_value = 90

        from backend.app.services.navigation_service import NavigationService
        self.orchestrator.nav_service = NavigationService()

        # Marathi Command
        res = self.orchestrator.handle_text_command("मला नागपूर रेल्वे स्टेशनला घेऊन चला")
        self.assertEqual(res["status"], "navigating")
        self.assertEqual(self.orchestrator.state, AssistantState.NAVIGATING)
        self.assertEqual(self.orchestrator.current_language, SupportedLanguage.MARATHI)

        # Stop command
        stop_res = self.orchestrator.handle_text_command("थांबा")
        self.assertEqual(stop_res["status"], "stopped")
        self.assertEqual(self.orchestrator.state, AssistantState.IDLE)


if __name__ == "__main__":
    unittest.main()

