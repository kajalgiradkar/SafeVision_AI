# tests/test_voice_and_emergency.py
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
NAV_ROOT = ROOT / "AI Accessibility + Safe Path Recomendation"
for p in (str(ROOT), str(NAV_ROOT)):
    if p in sys.path:
        sys.path.remove(p)
    sys.path.insert(0, p)

from fastapi.testclient import TestClient
from backend.app.main import app
from voice.command_manager import VoiceCommandManager, CommandType, ParsedCommand
from voice.output_manager import VoiceOutputManager, SpeechPriority
from voice.orchestrator import SafeVisionOrchestrator, AssistantState
from emergency.emergency_service import EmergencyService
from emergency.emergency_event import EmergencyStatus, EmergencyLocation
from emergency.emergency_contact import EmergencyContact
from backend.app.schemas.navigation import RouteSearchResponse, RouteItem


class TestVoiceCommandManager(unittest.TestCase):
    def setUp(self):
        self.cmd_mgr = VoiceCommandManager()

    def test_parse_navigation_commands(self):
        cmd1 = self.cmd_mgr.parse_command("Navigate to Nagpur Railway Station")
        self.assertEqual(cmd1.command_type, CommandType.NAVIGATION)
        self.assertEqual(cmd1.destination, "Nagpur Railway Station")

        cmd2 = self.cmd_mgr.parse_command("Take me to City Hospital")
        self.assertEqual(cmd2.command_type, CommandType.NAVIGATION)
        self.assertEqual(cmd2.destination, "City Hospital")

        cmd3 = self.cmd_mgr.parse_command("Directions to Sitabuldi Fort")
        self.assertEqual(cmd3.command_type, CommandType.NAVIGATION)
        self.assertEqual(cmd3.destination, "Sitabuldi Fort")

        cmd4 = self.cmd_mgr.parse_command("Start navigation")
        self.assertEqual(cmd4.command_type, CommandType.NAVIGATION)
        self.assertIsNone(cmd4.destination)

    def test_parse_emergency_commands(self):
        for phrase in ["Emergency", "Help me", "Send SOS", "SOS", "Danger", "I need help"]:
            cmd = self.cmd_mgr.parse_command(phrase)
            self.assertEqual(cmd.command_type, CommandType.EMERGENCY, f"Failed for phrase: {phrase}")

    def test_parse_confirmation_and_cancellation(self):
        for phrase in ["Confirm", "Yes", "Send it", "Confirm emergency", "Sure"]:
            cmd = self.cmd_mgr.parse_command(phrase)
            self.assertEqual(cmd.command_type, CommandType.CONFIRM, f"Failed for phrase: {phrase}")

        for phrase in ["Cancel", "No", "Cancel emergency", "Abort", "Nevermind"]:
            cmd = self.cmd_mgr.parse_command(phrase)
            self.assertEqual(cmd.command_type, CommandType.CANCEL, f"Failed for phrase: {phrase}")

    def test_parse_scene_and_location_commands(self):
        cmd_scene = self.cmd_mgr.parse_command("Describe surroundings")
        self.assertEqual(cmd_scene.command_type, CommandType.SCENE_DESCRIPTION)

        cmd_loc = self.cmd_mgr.parse_command("Where am I?")
        self.assertEqual(cmd_loc.command_type, CommandType.LOCATION)

        cmd_rep = self.cmd_mgr.parse_command("Repeat")
        self.assertEqual(cmd_rep.command_type, CommandType.REPEAT)

        cmd_stop = self.cmd_mgr.parse_command("Stop navigation")
        self.assertEqual(cmd_stop.command_type, CommandType.STOP)

        cmd_unk = self.cmd_mgr.parse_command("Blah blah gibberish xyz")
        self.assertEqual(cmd_unk.command_type, CommandType.UNKNOWN)


class TestVoiceOutputManager(unittest.TestCase):
    def setUp(self):
        self.mock_tts = MagicMock()
        self.out_mgr = VoiceOutputManager(tts_engine=self.mock_tts)
        self.out_mgr._phrase_timestamps.clear()

    def test_speech_cooldown_and_repeat(self):
        # First announcement works
        res1 = self.out_mgr.speak("Turn left ahead", priority=SpeechPriority.NAVIGATION_INSTRUCTION)
        self.assertTrue(res1)
        self.assertEqual(self.out_mgr.last_spoken_text, "Turn left ahead")

        # Immediate duplicate should be suppressed by cooldown
        res2 = self.out_mgr.speak("Turn left ahead", priority=SpeechPriority.NAVIGATION_INSTRUCTION)
        self.assertFalse(res2)

        # Force speech should bypass cooldown
        res3 = self.out_mgr.speak("Turn left ahead", priority=SpeechPriority.NAVIGATION_INSTRUCTION, force=True)
        self.assertTrue(res3)

        # Repeat last spoken
        self.out_mgr.repeat()
        self.assertEqual(self.out_mgr.last_spoken_text, "Turn left ahead")

    def test_emergency_priority_bypasses_cooldown(self):
        # Emergency priority always speaks
        res1 = self.out_mgr.speak("Emergency alert activated", priority=SpeechPriority.EMERGENCY)
        self.assertTrue(res1)
        res2 = self.out_mgr.speak("Emergency alert activated", priority=SpeechPriority.EMERGENCY)
        self.assertTrue(res2)


class TestEmergencyService(unittest.TestCase):
    def setUp(self):
        self.mock_gps = MagicMock()
        self.mock_gps.get_coordinates.return_value = (21.1458, 79.0882)
        self.mock_geo = MagicMock()
        self.mock_geo.get_address.return_value = "Sitabuldi, Nagpur, Maharashtra"

        self.service = EmergencyService(gps_provider=self.mock_gps, geocoder=self.mock_geo)

    def test_emergency_activation_requires_confirmation(self):
        event = self.service.activate(source="voice", reason="User fell", require_confirmation=True)
        self.assertEqual(event.status, EmergencyStatus.CONFIRMATION_REQUIRED)
        self.assertTrue(event.location.is_available)
        self.assertEqual(event.location.latitude, 21.1458)
        self.assertEqual(len(event.dispatch_log), 0)  # Not dispatched yet

    def test_emergency_confirmation_and_mock_dispatch(self):
        self.service.activate(source="voice", require_confirmation=True)
        confirmed_event = self.service.confirm()
        self.assertEqual(confirmed_event.status, EmergencyStatus.ACTIVATED)
        self.assertGreater(len(confirmed_event.dispatch_log), 0)
        self.assertEqual(confirmed_event.dispatch_log[0]["mode"], "MOCK_ALERT")
        self.assertTrue(confirmed_event.dispatch_log[0]["delivered"])

    def test_emergency_cancellation(self):
        self.service.activate(source="voice", require_confirmation=True)
        cancelled_event = self.service.cancel(reason="false_alarm")
        self.assertEqual(cancelled_event.status, EmergencyStatus.CANCELLED)
        self.assertEqual(cancelled_event.cancellation_reason, "false_alarm")

    def test_emergency_location_unavailable(self):
        mock_gps_fail = MagicMock()
        mock_gps_fail.get_coordinates.return_value = (None, None)
        service_no_loc = EmergencyService(gps_provider=mock_gps_fail)

        event = service_no_loc.activate(source="voice", require_confirmation=False)
        self.assertEqual(event.status, EmergencyStatus.ACTIVATED)
        self.assertFalse(event.location.is_available)
        self.assertIn("Location Unavailable", event.dispatch_log[0]["message_payload"]["location"])


class TestSafeVisionOrchestrator(unittest.TestCase):
    def setUp(self):
        self.mock_tts = MagicMock()
        self.out_mgr = VoiceOutputManager(tts_engine=self.mock_tts)
        self.out_mgr._phrase_timestamps.clear()

        self.mock_nav = MagicMock()
        self.mock_emergency = EmergencyService()
        self.mock_emergency._get_current_location = MagicMock(return_value=EmergencyLocation(
            latitude=21.1458, longitude=79.0882, address="Nagpur Center", is_available=True
        ))

        self.orchestrator = SafeVisionOrchestrator(
            output_manager=self.out_mgr,
            navigation_service=self.mock_nav,
            emergency_service=self.mock_emergency
        )

    def test_voice_workflow_emergency_and_confirmation(self):
        # 1. User says "Help me"
        res1 = self.orchestrator.handle_text_command("Help me")
        self.assertEqual(res1["status"], "confirmation_required")
        self.assertEqual(self.orchestrator.state, AssistantState.EMERGENCY_PENDING)

        # 2. User says "Confirm"
        res2 = self.orchestrator.handle_text_command("Confirm")
        self.assertEqual(res2["status"], "emergency_activated")
        self.assertEqual(self.orchestrator.state, AssistantState.EMERGENCY_ACTIVE)

    def test_voice_workflow_emergency_and_cancellation(self):
        self.orchestrator.handle_text_command("Emergency")
        self.assertEqual(self.orchestrator.state, AssistantState.EMERGENCY_PENDING)

        res_cancel = self.orchestrator.handle_text_command("Cancel")
        self.assertEqual(res_cancel["status"], "emergency_cancelled")
        self.assertEqual(self.orchestrator.state, AssistantState.IDLE)

    def test_voice_workflow_hindi_variant(self):
        # Hindi: मदद कर -> confirmation_required, पुष्टि कर -> emergency_activated
        res1 = self.orchestrator.handle_text_command("मदद कर")
        self.assertEqual(res1["status"], "confirmation_required")
        self.assertEqual(self.orchestrator.state, AssistantState.EMERGENCY_PENDING)

        res2 = self.orchestrator.handle_text_command("पुष्टि कर")
        self.assertEqual(res2["status"], "emergency_activated")
        self.assertEqual(self.orchestrator.state, AssistantState.EMERGENCY_ACTIVE)

    def test_voice_workflow_marathi_variant(self):
        # Marathi: मदत कर -> confirmation_required, पुष्टी कर -> emergency_activated
        res1 = self.orchestrator.handle_text_command("मदत कर")
        self.assertEqual(res1["status"], "confirmation_required")
        self.assertEqual(self.orchestrator.state, AssistantState.EMERGENCY_PENDING)

        res2 = self.orchestrator.handle_text_command("पुष्टी कर")
        self.assertEqual(res2["status"], "emergency_activated")
        self.assertEqual(self.orchestrator.state, AssistantState.EMERGENCY_ACTIVE)

    def test_voice_workflow_navigation(self):
        self.mock_nav.search_routes.return_value = RouteSearchResponse(
            origin_address="Nagpur Center",
            destination_address="Nagpur Railway Station",
            routes=[
                RouteItem(
                    route_id=1, summary="Station Rd", distance="1.2 km", duration="15 mins",
                    distance_meters=1200, duration_seconds=900, accessibility_score=85,
                    features={"footpath": True}, recommended=True
                )
            ],
            recommended_route_id=1,
            recommendation_message="Route 1 via Station Rd is recommended."
        )

        res = self.orchestrator.handle_text_command("Navigate to Nagpur Railway Station")
        self.assertEqual(res["status"], "navigating")
        self.assertEqual(self.orchestrator.state, AssistantState.NAVIGATING)
        self.assertEqual(res["recommended_route_id"], 1)

    def test_voice_workflow_location_query(self):
        res = self.orchestrator.handle_text_command("Where am I?")
        self.assertEqual(res["status"], "location")
        self.assertIn("Nagpur Center", res["message"])


class TestFastAPIEmergencyEndpoints(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_emergency_lifecycle_api(self):
        # 1. Activate
        res_act = self.client.post("/api/emergency/activate", json={"source": "api", "require_confirmation": True})
        self.assertEqual(res_act.status_code, 200)
        data_act = res_act.json()
        self.assertEqual(data_act["status"], "confirmation_required")

        # 2. Status
        res_stat = self.client.get("/api/emergency/status")
        self.assertEqual(res_stat.status_code, 200)
        self.assertEqual(res_stat.json()["status"], "confirmation_required")

        # 3. Confirm without contact should fail (400 or 422)
        res_no_contact = self.client.post("/api/emergency/confirm", json={})
        self.assertIn(res_no_contact.status_code, [400, 422])

        # 4. Confirm with invalid contact should fail (422)
        res_bad_contact = self.client.post(
            "/api/emergency/confirm",
            json={"contact_name": "Test", "contact_number": "not-a-number"}
        )
        self.assertEqual(res_bad_contact.status_code, 422)

        # 5. Confirm with valid contact
        res_conf = self.client.post(
            "/api/emergency/confirm",
            json={
                "contact_name": "Dr. Sarah",
                "contact_number": "+91 98765 43210",
                "latitude": 21.1458,
                "longitude": 79.0882,
                "address": "Sitabuldi, Nagpur"
            }
        )
        self.assertEqual(res_conf.status_code, 200)
        data_conf = res_conf.json()
        self.assertEqual(data_conf["status"], "activated")
        self.assertEqual(data_conf["contact_name"], "Dr. Sarah")
        self.assertEqual(data_conf["contact_number"], "******3210")
        self.assertGreater(len(data_conf["dispatch_log"]), 0)
        dispatch_entry = data_conf["dispatch_log"][0]
        self.assertEqual(dispatch_entry["contact_name"], "Dr. Sarah")
        self.assertEqual(dispatch_entry["contact_number"], "******3210")
        # Ensure full raw phone number is never exposed in dispatch log or payload
        self.assertNotIn("+91 98765 43210", str(data_conf["dispatch_log"]))

        # 6. Cancel
        res_canc = self.client.post("/api/emergency/cancel", json={"reason": "test_completed"})
        self.assertEqual(res_canc.status_code, 200)
        self.assertEqual(res_canc.json()["status"], "cancelled")


if __name__ == "__main__":
    unittest.main()
