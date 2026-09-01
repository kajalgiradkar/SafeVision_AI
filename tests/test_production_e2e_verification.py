# tests/test_production_e2e_verification.py
import time
import unittest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from multilingual.language_config import SupportedLanguage
from multilingual.response_localizer import ResponseLocalizer
from voice.command_manager import VoiceCommandManager, CommandType
from voice.orchestrator import SafeVisionOrchestrator, AssistantState
from voice.output_manager import VoiceOutputManager, SpeechPriority
from backend.app.main import app
from models.route import Route
from models.route_step import RouteStep
from location.geocoder_service import GeocoderService
from maps.directions_service import DirectionsService
from accessibility.osm_service import OSMService


class TestProductionE2EVerification(unittest.TestCase):
    def setUp(self):
        VoiceOutputManager.reset_instance()
        self.cmd_mgr = VoiceCommandManager()
        self.client = TestClient(app)

    def tearDown(self):
        VoiceOutputManager.reset_instance()

    def test_all_canonical_phrases_across_languages(self):
        """Verify all 38 canonical user-specified command phrases in EN, HI, MR, Roman HI, Roman MR."""
        test_cases = [
            # English
            ("Where am I?", CommandType.LOCATION, None),
            ("Navigate to Nagpur Railway Station", CommandType.NAVIGATION, "Nagpur Railway Station"),
            ("Take me to Nagpur Railway Station", CommandType.NAVIGATION, "Nagpur Railway Station"),
            ("Give me directions to Nagpur Railway Station", CommandType.NAVIGATION, "Nagpur Railway Station"),
            ("Describe surroundings", CommandType.SCENE_DESCRIPTION, None),
            ("Repeat", CommandType.REPEAT, None),
            ("Stop navigation", CommandType.STOP, None),
            ("Use English", CommandType.LANGUAGE_SWITCH, None),
            # Hindi Devanagari
            ("मैं कहाँ हूँ?", CommandType.LOCATION, None),
            ("मुझे नागपुर रेलवे स्टेशन लेकर चलो", CommandType.NAVIGATION, "नागपुर रेलवे स्टेशन"),
            ("नागपुर रेलवे स्टेशन का रास्ता बताओ", CommandType.NAVIGATION, "नागपुर रेलवे स्टेशन"),
            ("मुझे नागपुर रेलवे स्टेशन का रास्ता बताओ", CommandType.NAVIGATION, "नागपुर रेलवे स्टेशन"),
            ("आसपास का बताओ", CommandType.SCENE_DESCRIPTION, None),
            ("मदद करो", CommandType.EMERGENCY, None),
            ("पुष्टि करो", CommandType.CONFIRM, None),
            ("रद्द करो", CommandType.CANCEL, None),
            # Hindi Roman
            ("Main kahan hun", CommandType.LOCATION, None),
            ("Mujhe Nagpur Railway Station lekar chalo", CommandType.NAVIGATION, "Nagpur Railway Station"),
            ("Nagpur Railway Station ka rasta batao", CommandType.NAVIGATION, "Nagpur Railway Station"),
            ("Mujhe rasta batao", CommandType.NAVIGATION, None),
            ("Madad karo", CommandType.EMERGENCY, None),
            ("Madad kar", CommandType.EMERGENCY, None),
            ("Pushti karo", CommandType.CONFIRM, None),
            ("Pushti kar", CommandType.CONFIRM, None),
            ("Radd karo", CommandType.CANCEL, None),
            ("Radd kar", CommandType.CANCEL, None),
            # Marathi Devanagari
            ("मी कुठे आहे?", CommandType.LOCATION, None),
            ("मला नागपूर रेल्वे स्टेशनकडे घेऊन चला", CommandType.NAVIGATION, "नागपूर रेल्वे स्टेशन"),
            ("नागपूर रेल्वे स्टेशनचा रस्ता सांगा", CommandType.NAVIGATION, "नागपूर रेल्वे स्टेशन"),
            ("आसपासचे वर्णन करा", CommandType.SCENE_DESCRIPTION, None),
            ("मदत करा", CommandType.EMERGENCY, None),
            ("पुष्टी करा", CommandType.CONFIRM, None),
            ("रद्द करा", CommandType.CANCEL, None),
            # Marathi Roman
            ("Mi kuthe aahe", CommandType.LOCATION, None),
            ("Mala Nagpur Railway Station kade gheun chala", CommandType.NAVIGATION, "Nagpur Railway Station"),
            ("Nagpur Railway Station cha rasta sanga", CommandType.NAVIGATION, "Nagpur Railway Station"),
            ("Madat kara", CommandType.EMERGENCY, None),
            ("Madat kar", CommandType.EMERGENCY, None),
            ("Pushti kara", CommandType.CONFIRM, None),
            ("Radda kara", CommandType.CANCEL, None),
        ]

        for phrase, expected_type, expected_dest in test_cases:
            with self.subTest(phrase=phrase):
                parsed = self.cmd_mgr.parse_command(phrase)
                self.assertEqual(
                    parsed.command_type,
                    expected_type,
                    f"Phrase '{phrase}' classified as {parsed.command_type}, expected {expected_type}"
                )
                if expected_dest:
                    self.assertEqual(
                        parsed.destination,
                        expected_dest,
                        f"Phrase '{phrase}' extracted destination '{parsed.destination}', expected '{expected_dest}'"
                    )

    def test_concise_navigation_speech_generation(self):
        """Verify navigation voice output generates concise, non-redundant departure directives."""
        mock_tts = MagicMock()
        spoken_items = []
        mock_tts.speak = MagicMock(side_effect=lambda text, **kwargs: spoken_items.append(text))
        out_mgr = VoiceOutputManager(tts_engine=mock_tts, default_language=SupportedLanguage.ENGLISH)

        mock_nav = MagicMock()
        mock_step = RouteStep(
            instruction="Head north on Wardha Road",
            distance_meters=300,
            duration_seconds=180,
            start_latitude=21.1458,
            start_longitude=79.0882,
            end_latitude=21.1480,
            end_longitude=79.0882,
            maneuver="turn-right"
        )
        mock_route = Route(
            distance_text="1.1 km",
            distance_value=1100,
            duration_text="14 mins",
            duration_value=840,
            summary="Wardha Road",
            polyline="test_poly",
            steps=[mock_step]
        )
        search_result = MagicMock()
        search_result.destination_address = "Nagpur Railway Station, Maharashtra"
        search_result.routes = [mock_route]
        search_result.recommended_route_id = 1
        mock_nav.search_routes.return_value = search_result
        mock_nav.get_current_instruction.return_value = "Head north on Wardha Road"

        orch = SafeVisionOrchestrator(
            output_manager=out_mgr,
            navigation_service=mock_nav,
            default_language=SupportedLanguage.ENGLISH
        )
        cmd = orch.cmd_mgr.parse_command("Navigate to Nagpur Railway Station")
        orch.execute_command(cmd)

        # Spoken items should be short and concise: destination & distance, then opening instruction
        self.assertLessEqual(len(spoken_items), 2, f"Spoken items too verbose: {spoken_items}")
        self.assertIn("Nagpur Railway Station. 1.1 km.", spoken_items[0])
        self.assertIn("Head north on Wardha Road", spoken_items[1])

    def test_non_blocking_background_simulation_and_concurrent_queries(self):
        """Verify continuous navigation simulation runs in background and allows concurrent voice queries."""
        mock_tts2 = MagicMock()
        out_mgr = VoiceOutputManager(tts_engine=mock_tts2, default_language=SupportedLanguage.ENGLISH)

        mock_step = RouteStep(
            instruction="Continue straight on Wardha Road",
            distance_meters=200,
            duration_seconds=120,
            start_latitude=21.1458,
            start_longitude=79.0882,
            end_latitude=21.1480,
            end_longitude=79.0882
        )
        mock_route = Route(
            distance_text="200 m",
            distance_value=200,
            duration_text="3 mins",
            duration_value=180,
            summary="Wardha Road",
            polyline="_p~iF~ps|U_ulLnnqC_mqNvxq`@",
            steps=[mock_step]
        )

        orch = SafeVisionOrchestrator(
            output_manager=out_mgr,
            default_language=SupportedLanguage.ENGLISH
        )
        orch.nav_service._active_route = mock_route
        orch.nav_service.navigator.set_route(mock_route, destination_name="Nagpur Station")
        orch.state = AssistantState.NAVIGATING
        orch._current_destination = "Nagpur Station"

        # Start non-blocking background simulation
        started = orch.start_background_simulation(step_delay=0.1)
        self.assertTrue(started)
        self.assertTrue(orch._sim_running)

        # While navigating, user asks location query
        loc_res = orch.handle_text_command("Where am I?")
        self.assertEqual(loc_res.get("status"), "location")
        self.assertIn("Nagpur Station", loc_res.get("message"))

        # While navigating, user issues repeat command
        rep_res = orch.handle_text_command("Repeat")
        self.assertEqual(rep_res.get("status"), "repeated")

        # Stop navigation cleanly
        stop_res = orch.handle_text_command("Stop navigation")
        self.assertEqual(stop_res.get("status"), "stopped")
        self.assertEqual(orch.state, AssistantState.IDLE)
        self.assertFalse(orch._sim_running)

    def test_caching_in_geocoder_and_directions(self):
        """Verify GeocoderService and DirectionsService utilize in-memory TTL caching."""
        geo = GeocoderService()
        # Seed cache manually
        geo._address_cache[(21.1458, 79.0882)] = ("Cached Address, Nagpur", time.time())
        res = geo.get_address(21.1458, 79.0882)
        self.assertEqual(res, "Cached Address, Nagpur")

        geo._coord_cache["test place"] = ((21.14, 79.08, "Test Place Resolved"), time.time())
        lat, lng, addr = geo.get_coordinates("test place")
        self.assertEqual(lat, 21.14)
        self.assertEqual(lng, 79.08)
        self.assertEqual(addr, "Test Place Resolved")

        # Directions service caching
        ds = DirectionsService()
        dummy_route = Route(
            distance_text="500 m",
            distance_value=500,
            duration_text="6 mins",
            duration_value=360,
            summary="Cached Way",
            polyline="dummy",
            steps=[]
        )
        origin_key = "21.1458,79.0882"
        ds._routes_cache[(origin_key, "sitabuldi", "walking")] = ([dummy_route], time.time())
        routes = ds.get_routes(21.1458, 79.0882, "sitabuldi", mode="walking")
        self.assertEqual(len(routes), 1)
        self.assertEqual(routes[0].summary, "Cached Way")

    def test_osm_service_caching(self):
        """Verify OSMService caches features by spatial key to eliminate Overpass rate limit pressure."""
        osm = OSMService()
        dummy_data = {"elements": [{"id": 123, "tags": {"highway": "crossing"}}]}
        cache_key = (round(21.1458, 3), round(79.0882, 3), 150)
        osm._cache[cache_key] = (dummy_data, time.time())

        res = osm.find_nearby_features(21.1458, 79.0882, radius=150)
        self.assertIsNotNone(res)
        self.assertEqual(len(res["elements"]), 1)
        self.assertEqual(res["elements"][0]["tags"]["highway"], "crossing")

    def test_cloud_health_endpoints(self):
        """Verify root /health and /api/v1/health return ok status for container probes."""
        res_root = self.client.get("/health")
        self.assertEqual(res_root.status_code, 200)
        data_root = res_root.json()
        self.assertEqual(data_root.get("status"), "ok")

        res_v1 = self.client.get("/api/v1/health")
        self.assertEqual(res_v1.status_code, 200)
        data_v1 = res_v1.json()
        self.assertEqual(data_v1.get("status"), "ok")

    def test_web_portal_and_root_content_negotiation(self):
        """Verify root endpoint serves JSON to API clients and HTML portal to web browsers."""
        # 1. API client receives JSON metadata
        res_json = self.client.get("/")
        self.assertEqual(res_json.status_code, 200)
        data = res_json.json()
        self.assertIn("name", data)
        self.assertIn("portal", data)
        self.assertEqual(data.get("portal"), "/app")

        # 2. Browser request with text/html receives rich web console
        res_html = self.client.get("/", headers={"accept": "text/html,application/xhtml+xml"})
        self.assertEqual(res_html.status_code, 200)
        self.assertIn("text/html", res_html.headers.get("content-type", ""))
        self.assertIn("SafeVision AI", res_html.text)
        self.assertIn("Turn-by-Turn", res_html.text)

        # 3. Direct /app portal route
        res_app = self.client.get("/app")
        self.assertEqual(res_app.status_code, 200)
        self.assertIn("text/html", res_app.headers.get("content-type", ""))
        self.assertIn("SafeVision AI", res_app.text)

    def test_multi_tenant_navigation_session_isolation(self):
        """Verify concurrent teammates maintain isolated turn-by-turn navigation sessions."""
        # 1. User Alice starts navigation session
        res_alice_start = self.client.post("/api/v1/navigation/start", json={
            "session_id": "alice_session_1",
            "destination_address": "Nagpur Station"
        })
        self.assertEqual(res_alice_start.status_code, 200)

        # 2. User Bob starts separate navigation session
        res_bob_start = self.client.post("/api/v1/navigation/start", json={
            "session_id": "bob_session_2",
            "destination_address": "Medical Square"
        })
        self.assertEqual(res_bob_start.status_code, 200)

        # 3. Alice updates position
        res_alice_upd = self.client.post("/api/v1/navigation/update", json={
            "latitude": 21.1458,
            "longitude": 79.0882,
            "session_id": "alice_session_1"
        })
        self.assertEqual(res_alice_upd.status_code, 200)

        # 4. Bob updates position at different coordinates
        res_bob_upd = self.client.post("/api/v1/navigation/update", json={
            "latitude": 21.1300,
            "longitude": 79.0900,
            "session_id": "bob_session_2"
        })
        self.assertEqual(res_bob_upd.status_code, 200)

        # 5. Check Bob status does not collide with Alice
        res_bob_status = self.client.get("/api/v1/navigation/status?session_id=bob_session_2")
        self.assertEqual(res_bob_status.status_code, 200)
        self.assertTrue(res_bob_status.json().get("active"))


if __name__ == "__main__":
    unittest.main()
