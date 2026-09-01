# tests/test_off_route_and_reroute.py
"""
Unit tests for Bearing Calculation, Off-Route Detection, Rerouting Debouncing, and Maneuver Localization.
"""
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock

ROOT = Path(__file__).resolve().parents[1]
NAV_DIR = ROOT / "AI Accessibility + Safe Path Recomendation"
for p in (str(ROOT), str(NAV_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from navigation.turn_by_turn_navigator import TurnByTurnNavigator, NavigationEvent, calculate_bearing
from models.route import Route
from models.route_step import RouteStep
from multilingual.language_config import SupportedLanguage
from multilingual.response_localizer import ResponseLocalizer
from backend.app.services.navigation_service import NavigationService


class TestBearingCalculation(unittest.TestCase):
    def test_due_north(self):
        bearing = calculate_bearing(21.0, 79.0, 22.0, 79.0)
        self.assertAlmostEqual(bearing, 0.0, delta=1.0)

    def test_due_east(self):
        bearing = calculate_bearing(21.0, 79.0, 21.0, 80.0)
        self.assertAlmostEqual(bearing, 90.0, delta=1.0)

    def test_due_south(self):
        bearing = calculate_bearing(22.0, 79.0, 21.0, 79.0)
        self.assertAlmostEqual(bearing, 180.0, delta=1.0)

    def test_due_west(self):
        bearing = calculate_bearing(21.0, 80.0, 21.0, 79.0)
        self.assertAlmostEqual(bearing, 270.0, delta=1.0)


class TestOffRouteSmoothing(unittest.TestCase):
    def setUp(self):
        self.step = RouteStep(
            instruction="Head north on Wardha Road",
            distance_meters=500,
            duration_seconds=360,
            start_latitude=21.1400,
            start_longitude=79.0880,
            end_latitude=21.1450,
            end_longitude=79.0880,
            maneuver="straight"
        )
        self.route = Route(
            distance_text="500 m",
            distance_value=500,
            duration_text="6 mins",
            duration_value=360,
            summary="Wardha Road",
            polyline="",
            steps=[self.step]
        )
        self.navigator = TurnByTurnNavigator(
            route=self.route,
            destination_name="Destination",
            off_route_threshold_meters=75.0
        )

    def test_on_route_stay(self):
        # 10m off route (within 75m threshold)
        up = self.navigator.update_location(21.1420, 79.0881)
        self.assertFalse(up.is_off_route)
        self.assertEqual(up.event, NavigationEvent.ON_TRACK)

    def test_large_deviation_triggers_off_route(self):
        # 500m off route
        up = self.navigator.update_location(21.1420, 79.0950)
        self.assertTrue(up.is_off_route)
        self.assertEqual(up.event, NavigationEvent.OFF_ROUTE)
        self.assertTrue(up.should_announce)


class TestRerouteDebounceAndLoopPrevention(unittest.TestCase):
    def setUp(self):
        self.service = NavigationService()
        self.service._destination_address = "Sitabuldi, Nagpur"
        self.service.search_routes = MagicMock(return_value="mock_search_response")

    def test_reroute_debounce(self):
        # First call succeeds
        res1 = self.service.reroute(21.1458, 79.0882)
        self.assertEqual(res1, "mock_search_response")

        # Immediate follow-up is debounced (within 3 seconds)
        res2 = self.service.reroute(21.1459, 79.0883)
        self.assertIsNone(res2)

    def test_reroute_loop_prevention(self):
        self.service._reroute_count = 10  # Hit max limit
        res = self.service.reroute(21.1458, 79.0882)
        self.assertIsNone(res)


class TestManeuverTranslation(unittest.TestCase):
    def test_turn_right_translation(self):
        hi = ResponseLocalizer.translate_maneuver("Turn right onto Station Road", SupportedLanguage.HINDI)
        self.assertIn("दाएँ मुड़ें", hi)
        self.assertIn("Station Road", hi)

        mr = ResponseLocalizer.translate_maneuver("Turn right onto Station Road", SupportedLanguage.MARATHI)
        self.assertIn("उजवीकडे वळा", mr)
        self.assertIn("Station Road", mr)

    def test_turn_left_translation(self):
        hi = ResponseLocalizer.translate_maneuver("Turn left", SupportedLanguage.HINDI)
        self.assertEqual(hi, "बाएँ मुड़ें")

        mr = ResponseLocalizer.translate_maneuver("Turn left", SupportedLanguage.MARATHI)
        self.assertEqual(mr, "डावीकडे वळा")

    def test_continue_straight_translation(self):
        hi = ResponseLocalizer.translate_maneuver("Continue straight", SupportedLanguage.HINDI)
        self.assertEqual(hi, "सीधे चलते रहें")

        mr = ResponseLocalizer.translate_maneuver("Continue straight", SupportedLanguage.MARATHI)
        self.assertEqual(mr, "सरळ पुढे चालत रहा")


if __name__ == "__main__":
    unittest.main()
