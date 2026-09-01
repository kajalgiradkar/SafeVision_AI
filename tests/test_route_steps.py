# tests/test_route_steps.py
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
from maps.directions_service import DirectionsService, clean_html_instruction
from backend.app.schemas.navigation import RouteStepItem, RouteItem, RouteSearchRequest, OriginLocation
from backend.app.services.navigation_service import NavigationService


class TestRouteStepModel(unittest.TestCase):
    def test_route_step_creation_full(self):
        step = RouteStep(
            instruction="Turn left onto Wardha Road",
            distance_meters=250,
            duration_seconds=180,
            start_latitude=21.1458,
            start_longitude=79.0882,
            end_latitude=21.1470,
            end_longitude=79.0900,
            maneuver="turn-left",
            polyline="a~l~Fjk_uO_..."
        )

        self.assertEqual(step.instruction, "Turn left onto Wardha Road")
        self.assertEqual(step.distance_meters, 250)
        self.assertEqual(step.duration_seconds, 180)
        self.assertEqual(step.start_latitude, 21.1458)
        self.assertEqual(step.start_longitude, 79.0882)
        self.assertEqual(step.end_latitude, 21.1470)
        self.assertEqual(step.end_longitude, 79.0900)
        self.assertEqual(step.maneuver, "turn-left")
        self.assertEqual(step.polyline, "a~l~Fjk_uO_...")

    def test_route_step_creation_minimal_defaults(self):
        step = RouteStep(
            instruction="Walk straight",
            distance_meters=100,
            duration_seconds=70,
            start_latitude=21.1000,
            start_longitude=79.0500,
            end_latitude=21.1010,
            end_longitude=79.0510
        )

        self.assertEqual(step.instruction, "Walk straight")
        self.assertIsNone(step.maneuver)
        self.assertIsNone(step.polyline)

    def test_route_step_to_dict(self):
        step = RouteStep(
            instruction="Turn right",
            distance_meters=50,
            duration_seconds=30,
            start_latitude=21.1,
            start_longitude=79.1,
            end_latitude=21.2,
            end_longitude=79.2,
            maneuver="turn-right"
        )
        d = step.to_dict()
        self.assertEqual(d["instruction"], "Turn right")
        self.assertEqual(d["distance_meters"], 50)
        self.assertEqual(d["duration_seconds"], 30)
        self.assertEqual(d["maneuver"], "turn-right")
        self.assertEqual(d["start_latitude"], 21.1)
        self.assertEqual(d["end_latitude"], 21.2)
        self.assertIsNone(d["polyline"])

    def test_route_step_repr(self):
        step = RouteStep(
            instruction="Head north",
            distance_meters=120,
            duration_seconds=85,
            start_latitude=21.0,
            start_longitude=79.0,
            end_latitude=21.1,
            end_longitude=79.1,
            maneuver="straight"
        )
        rep = repr(step)
        self.assertIn("Head north", rep)
        self.assertIn("120m", rep)
        self.assertIn("85s", rep)


class TestHtmlInstructionCleaning(unittest.TestCase):
    def test_clean_basic_bold_tags(self):
        raw = "<b>Turn right</b> onto <b>Wardha Road</b>"
        cleaned = clean_html_instruction(raw)
        self.assertEqual(cleaned, "Turn right onto Wardha Road")

    def test_clean_nested_and_multiple_tags(self):
        raw = "Head <b>north</b> on <i>Station Rd</i> toward <b>Main Ave</b>"
        cleaned = clean_html_instruction(raw)
        self.assertEqual(cleaned, "Head north on Station Rd toward Main Ave")

    def test_clean_div_and_br_tags_preserves_word_boundaries(self):
        raw = "Head <b>north</b><div style=\"font-size:0.9em\">Pass by State Bank of India (on the left)</div>"
        cleaned = clean_html_instruction(raw)
        self.assertEqual(cleaned, "Head north Pass by State Bank of India (on the left)")

    def test_clean_html_entities(self):
        raw = "Turn <b>left</b> at &quot;City Square&quot; &amp; proceed &lt;slowly&gt;"
        cleaned = clean_html_instruction(raw)
        self.assertEqual(cleaned, "Turn left at \"City Square\" & proceed <slowly>")

    def test_clean_empty_and_none(self):
        self.assertEqual(clean_html_instruction(""), "")
        self.assertEqual(clean_html_instruction(None), "")
        self.assertEqual(clean_html_instruction("   "), "")

    def test_directions_service_static_cleaner(self):
        raw = "<b>Continue straight</b>"
        self.assertEqual(DirectionsService.clean_html_instruction(raw), "Continue straight")


class TestRouteWithAndWithoutSteps(unittest.TestCase):
    def test_route_without_steps_defaults_to_empty_list(self):
        route = Route(
            distance_text="1.2 km",
            distance_value=1200,
            duration_text="15 mins",
            duration_value=900,
            summary="Sitabuldi Main Rd",
            polyline=""
        )
        self.assertEqual(route.steps, [])
        self.assertEqual(len(route.steps), 0)

        # Route to_dict with empty steps
        r_dict = route.to_dict()
        self.assertEqual(r_dict["steps"], [])
        self.assertEqual(r_dict["summary"], "Sitabuldi Main Rd")

    def test_route_with_steps(self):
        step1 = RouteStep(
            instruction="Head north",
            distance_meters=100,
            duration_seconds=80,
            start_latitude=21.145,
            start_longitude=79.088,
            end_latitude=21.146,
            end_longitude=79.088
        )
        step2 = RouteStep(
            instruction="Turn left onto Wardha Road",
            distance_meters=400,
            duration_seconds=300,
            start_latitude=21.146,
            start_longitude=79.088,
            end_latitude=21.150,
            end_longitude=79.085,
            maneuver="turn-left"
        )
        route = Route(
            distance_text="500 m",
            distance_value=500,
            duration_text="6 mins",
            duration_value=380,
            summary="Wardha Rd",
            polyline="",
            steps=[step1, step2]
        )

        self.assertEqual(len(route.steps), 2)
        self.assertEqual(route.steps[0].instruction, "Head north")
        self.assertEqual(route.steps[1].instruction, "Turn left onto Wardha Road")

        r_dict = route.to_dict()
        self.assertEqual(len(r_dict["steps"]), 2)
        self.assertEqual(r_dict["steps"][1]["maneuver"], "turn-left")


class TestDirectionsServiceStepParsing(unittest.TestCase):
    def setUp(self):
        self.service = DirectionsService()

    def test_parse_single_step(self):
        raw_step = {
            "distance": {"text": "0.3 km", "value": 320},
            "duration": {"text": "4 mins", "value": 240},
            "end_location": {"lat": 21.149, "lng": 79.091},
            "html_instructions": "<b>Turn right</b> onto <b>Central Avenue</b>",
            "polyline": {"points": "_p~iF~ps|U_ulLnnqC_mqNvxq`@"},
            "start_location": {"lat": 21.146, "lng": 79.088},
            "travel_mode": "WALKING",
            "maneuver": "turn-right"
        }

        step = self.service.parse_step(raw_step)
        self.assertEqual(step.instruction, "Turn right onto Central Avenue")
        self.assertEqual(step.distance_meters, 320)
        self.assertEqual(step.duration_seconds, 240)
        self.assertEqual(step.start_latitude, 21.146)
        self.assertEqual(step.start_longitude, 79.088)
        self.assertEqual(step.end_latitude, 21.149)
        self.assertEqual(step.end_longitude, 79.091)
        self.assertEqual(step.maneuver, "turn-right")
        self.assertEqual(step.polyline, "_p~iF~ps|U_ulLnnqC_mqNvxq`@")

    def test_parse_step_with_missing_or_primitive_data(self):
        raw_step = {
            "distance": 150,
            "duration": 100,
            "end_location": {"lat": "21.15", "lng": "79.09"},
            "html_instructions": "Walk straight",
            "polyline": "points_string",
            "start_location": {"lat": "21.14", "lng": "79.08"}
        }

        step = self.service.parse_step(raw_step)
        self.assertEqual(step.instruction, "Walk straight")
        self.assertEqual(step.distance_meters, 150)
        self.assertEqual(step.duration_seconds, 100)
        self.assertEqual(step.start_latitude, 21.14)
        self.assertIsNone(step.maneuver)
        self.assertEqual(step.polyline, "points_string")

    @patch("maps.directions_service.requests.get")
    def test_get_routes_extracts_steps(self, mock_get):
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "status": "OK",
            "routes": [
                {
                    "summary": "Wardha Rd",
                    "overview_polyline": {"points": "mock_overview"},
                    "legs": [
                        {
                            "distance": {"text": "1.0 km", "value": 1000},
                            "duration": {"text": "12 mins", "value": 720},
                            "steps": [
                                {
                                    "html_instructions": "Head <b>north</b>",
                                    "distance": {"text": "0.4 km", "value": 400},
                                    "duration": {"text": "5 mins", "value": 300},
                                    "start_location": {"lat": 21.145, "lng": 79.088},
                                    "end_location": {"lat": 21.148, "lng": 79.088},
                                    "maneuver": None,
                                    "polyline": {"points": "poly1"}
                                },
                                {
                                    "html_instructions": "Turn <b>right</b> onto <b>Station Rd</b>",
                                    "distance": {"text": "0.6 km", "value": 600},
                                    "duration": {"text": "7 mins", "value": 420},
                                    "start_location": {"lat": 21.148, "lng": 79.088},
                                    "end_location": {"lat": 21.148, "lng": 79.094},
                                    "maneuver": "turn-right",
                                    "polyline": {"points": "poly2"}
                                }
                            ]
                        }
                    ]
                }
            ]
        }
        mock_get.return_value = mock_response

        with patch("maps.directions_service.GOOGLE_MAPS_DIRECTIONS_API_KEY", "test_key"):
            routes = self.service.get_routes(21.145, 79.088, "Nagpur Station")

        self.assertEqual(len(routes), 1)
        route = routes[0]
        self.assertEqual(route.summary, "Wardha Rd")
        self.assertEqual(len(route.steps), 2)
        self.assertEqual(route.steps[0].instruction, "Head north")
        self.assertEqual(route.steps[1].instruction, "Turn right onto Station Rd")
        self.assertEqual(route.steps[1].maneuver, "turn-right")


class TestNavigationServiceAndSchemasWithSteps(unittest.TestCase):
    def test_pydantic_route_schema_with_steps(self):
        step_item = RouteStepItem(
            instruction="Turn left onto Wardha Rd",
            distance_meters=250,
            duration_seconds=180,
            maneuver="turn-left",
            start_latitude=21.145,
            start_longitude=79.088,
            end_latitude=21.147,
            end_longitude=79.090
        )
        route_item = RouteItem(
            route_id=1,
            summary="Wardha Rd",
            distance="1.2 km",
            duration="15 mins",
            distance_meters=1200,
            duration_seconds=900,
            accessibility_score=85,
            features={"footpath": 80, "crossing": 90},
            recommended=True,
            steps=[step_item]
        )

        d = route_item.model_dump()
        self.assertIn("steps", d)
        self.assertEqual(len(d["steps"]), 1)
        self.assertEqual(d["steps"][0]["instruction"], "Turn left onto Wardha Rd")

    @patch("backend.app.services.navigation_service.GeocoderService")
    @patch("backend.app.services.navigation_service.DirectionsService")
    @patch("backend.app.services.navigation_service.AccessibilityAnalyzer")
    @patch("backend.app.services.navigation_service.AccessibilityScoreEngine")
    def test_navigation_service_search_routes_populates_steps(
        self,
        mock_score_engine_cls,
        mock_analyzer_cls,
        mock_directions_cls,
        mock_geocoder_cls
    ):
        mock_geo = mock_geocoder_cls.return_value
        mock_geo.get_coordinates.return_value = (21.1500, 79.0900, "Nagpur Station, Nagpur")
        mock_geo.get_address.return_value = "Sitabuldi, Nagpur"

        step = RouteStep(
            instruction="Turn right onto Central Ave",
            distance_meters=300,
            duration_seconds=200,
            start_latitude=21.145,
            start_longitude=79.088,
            end_latitude=21.147,
            end_longitude=79.090,
            maneuver="turn-right"
        )
        route = Route(
            distance_text="1.0 km",
            distance_value=1000,
            duration_text="12 mins",
            duration_value=720,
            summary="Central Ave",
            polyline="",
            steps=[step]
        )

        mock_dir = mock_directions_cls.return_value
        mock_dir.get_routes.return_value = [route]

        mock_analyzer = mock_analyzer_cls.return_value
        mock_access_data = MagicMock()
        mock_access_data.to_dict.return_value = {"footpath": 90}
        mock_analyzer.analyze.return_value = mock_access_data

        mock_engine = mock_score_engine_cls.return_value
        mock_engine.calculate.return_value = 88

        nav_service = NavigationService()
        req = RouteSearchRequest(
            origin=OriginLocation(latitude=21.145, longitude=79.088),
            destination="Nagpur Station"
        )
        response = nav_service.search_routes(req)

        self.assertEqual(len(response.routes), 1)
        rec_route = response.routes[0]
        self.assertEqual(len(rec_route.steps), 1)
        self.assertEqual(rec_route.steps[0].instruction, "Turn right onto Central Ave")
        self.assertEqual(rec_route.steps[0].maneuver, "turn-right")

    @patch("backend.app.services.navigation_service.GeocoderService")
    @patch("backend.app.services.navigation_service.DirectionsService")
    @patch("backend.app.services.navigation_service.AccessibilityAnalyzer")
    @patch("backend.app.services.navigation_service.AccessibilityScoreEngine")
    def test_search_routes_with_driving_mode(
        self,
        mock_score_engine_cls,
        mock_analyzer_cls,
        mock_directions_cls,
        mock_geocoder_cls
    ):
        mock_geo = mock_geocoder_cls.return_value
        mock_geo.get_coordinates.return_value = (21.1500, 79.0900, "Nagpur Station, Nagpur")
        mock_geo.get_address.return_value = "Sitabuldi, Nagpur"

        step1 = RouteStep(
            instruction="Head north on Wardha Rd",
            distance_meters=15000,
            duration_seconds=1200,
            start_latitude=20.923,
            start_longitude=79.007,
            end_latitude=21.050,
            end_longitude=79.050,
            maneuver="straight"
        )
        step2 = RouteStep(
            instruction="Continue onto Central Ave",
            distance_meters=12195,
            duration_seconds=900,
            start_latitude=21.050,
            start_longitude=79.050,
            end_latitude=21.152,
            end_longitude=79.088,
            maneuver="straight"
        )
        driving_route = Route(
            distance_text="27.2 km",
            distance_value=27195,
            duration_text="35 mins",
            duration_value=2100,
            summary="NH 44",
            polyline="",
            steps=[step1, step2]
        )

        mock_dir = mock_directions_cls.return_value
        mock_dir.get_routes.return_value = [driving_route]

        mock_analyzer = mock_analyzer_cls.return_value
        mock_access_data = MagicMock()
        mock_access_data.to_dict.return_value = {"traffic": 80}
        mock_analyzer.analyze.return_value = mock_access_data

        mock_engine = mock_score_engine_cls.return_value
        mock_engine.calculate.return_value = 85

        nav_service = NavigationService()
        req = RouteSearchRequest(
            origin=OriginLocation(latitude=20.923, longitude=79.007),
            destination="Nagpur Station",
            travel_mode="driving"
        )
        response = nav_service.search_routes(req)

        mock_dir.get_routes.assert_called_once_with(20.923, 79.007, "21.15,79.09", mode="driving")
        self.assertEqual(len(response.routes), 1)
        r = response.routes[0]
        self.assertEqual(r.distance_meters, 27195)
        self.assertEqual(r.duration_seconds, 2100)
        self.assertEqual(len(r.steps), 2)


if __name__ == "__main__":
    unittest.main()

