# tests/test_e2e_integration.py
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
NAV_ROOT = ROOT / "AI Accessibility + Safe Path Recomendation"
for p in (str(ROOT), str(NAV_ROOT)):
    if p in sys.path:
        sys.path.remove(p)
    sys.path.insert(0, p)

from voice.orchestrator import SafeVisionOrchestrator, AssistantState
from voice.command_manager import VoiceCommandManager, CommandType
from voice.output_manager import VoiceOutputManager, SpeechPriority
from emergency.emergency_service import EmergencyService
from emergency.emergency_event import EmergencyLocation
from multilingual.language_config import SupportedLanguage
from multilingual.response_localizer import ResponseLocalizer
from backend.app.services.scene_service import SceneService
from backend.app.services.navigation_service import NavigationService
from backend.app.schemas.navigation import RouteSearchResponse, RouteItem


class TestEndToEndSafeVisionIntegration(unittest.TestCase):
    def setUp(self):
        self.mock_tts = MagicMock()
        self.out_mgr = VoiceOutputManager(tts_engine=self.mock_tts)
        self.out_mgr._phrase_timestamps.clear()

        self.mock_nav = MagicMock(spec=NavigationService)
        self.mock_scene = MagicMock(spec=SceneService)
        self.mock_emergency = EmergencyService()
        self.mock_emergency._get_current_location = MagicMock(return_value=EmergencyLocation(
            latitude=21.1458, longitude=79.0882, address="Sitabuldi, Nagpur", is_available=True
        ))

        self.orchestrator = SafeVisionOrchestrator(
            output_manager=self.out_mgr,
            navigation_service=self.mock_nav,
            emergency_service=self.mock_emergency,
            scene_service=self.mock_scene,
            default_language=SupportedLanguage.ENGLISH
        )

    # 1. English Voice Workflow
    def test_e2e_english_workflow(self):
        # Switch to English
        res_lang = self.orchestrator.handle_text_command("Use English")
        self.assertEqual(self.orchestrator.current_language, SupportedLanguage.ENGLISH)
        self.assertEqual(res_lang["status"], "language_switched")

        # Scene inquiry
        res_scene = self.orchestrator.handle_text_command("What is ahead?")
        self.assertEqual(res_scene["status"], "scene_requested")

    # 2. Hindi Voice Workflow
    def test_e2e_hindi_workflow(self):
        # Switch to Hindi
        res_lang = self.orchestrator.handle_text_command("हिंदी में बोलो")
        self.assertEqual(self.orchestrator.current_language, SupportedLanguage.HINDI)
        self.assertEqual(res_lang["status"], "language_switched")

        # Scene inquiry
        res_scene = self.orchestrator.handle_text_command("आगे क्या है?")
        self.assertEqual(res_scene["status"], "scene_requested")

    # 3. Marathi Voice Workflow
    def test_e2e_marathi_workflow(self):
        # Switch to Marathi
        res_lang = self.orchestrator.handle_text_command("मराठीत बोला")
        self.assertEqual(self.orchestrator.current_language, SupportedLanguage.MARATHI)
        self.assertEqual(res_lang["status"], "language_switched")

        # Scene inquiry
        res_scene = self.orchestrator.handle_text_command("पुढे काय आहे?")
        self.assertEqual(res_scene["status"], "scene_requested")

    # 4. Multilingual Navigation Extraction
    def test_e2e_multilingual_navigation(self):
        self.mock_nav.search_routes.return_value = RouteSearchResponse(
            origin_address="Sitabuldi, Nagpur",
            destination_address="Nagpur Railway Station",
            routes=[
                RouteItem(
                    route_id=1, summary="Station Rd", distance="1.0 km", duration="12 mins",
                    distance_meters=1000, duration_seconds=720, accessibility_score=85,
                    features={"footpath": True}, recommended=True
                )
            ],
            recommended_route_id=1,
            recommendation_message="Route 1 is recommended."
        )

        # English
        cmd_en = self.orchestrator.cmd_mgr.parse_command("Take me to Nagpur Railway Station")
        self.assertEqual(cmd_en.destination, "Nagpur Railway Station")

        # Hindi
        cmd_hi = self.orchestrator.cmd_mgr.parse_command("मुझे नागपुर रेलवे स्टेशन ले चलो")
        self.assertEqual(cmd_hi.destination, "नागपुर रेलवे स्टेशन")

        # Marathi
        cmd_mr = self.orchestrator.cmd_mgr.parse_command("मला नागपूर रेल्वे स्टेशनला घेऊन चला")
        self.assertEqual(cmd_mr.destination, "नागपूर रेल्वे स्टेशन")

    # 5. Multilingual Emergency SOS Cycle
    def test_e2e_emergency_sos_cycle_hindi(self):
        self.orchestrator.set_language(SupportedLanguage.HINDI)

        # 1. Trigger
        res_em = self.orchestrator.handle_text_command("मदद करो")
        self.assertEqual(self.orchestrator.state, AssistantState.EMERGENCY_PENDING)
        self.assertEqual(res_em["status"], "confirmation_required")

        # 2. Confirm
        res_conf = self.orchestrator.handle_text_command("पुष्टि करें")
        self.assertEqual(self.orchestrator.state, AssistantState.EMERGENCY_ACTIVE)
        self.assertEqual(res_conf["status"], "emergency_activated")
        self.assertGreater(len(res_conf["event"]["dispatch_log"]), 0)

    # 6. Repeat and Stop Navigation
    def test_e2e_repeat_and_stop(self):
        self.orchestrator.set_language(SupportedLanguage.MARATHI)
        self.orchestrator.state = AssistantState.NAVIGATING

        # Stop
        res_stop = self.orchestrator.handle_text_command("नेव्हिगेशन थांबवा")
        self.assertEqual(self.orchestrator.state, AssistantState.IDLE)
        self.assertEqual(res_stop["status"], "stopped")

        # Repeat
        res_rep = self.orchestrator.handle_text_command("पुन्हा सांगा")
        self.assertEqual(res_rep["status"], "repeated")

    # 7. Language Switch Sequence
    def test_e2e_language_switching_sequence(self):
        # EN -> HI
        self.orchestrator.handle_text_command("हिंदी में बोलो")
        self.assertEqual(self.orchestrator.current_language, SupportedLanguage.HINDI)

        # HI -> MR
        self.orchestrator.handle_text_command("मराठीत बोला")
        self.assertEqual(self.orchestrator.current_language, SupportedLanguage.MARATHI)

        # MR -> EN
        self.orchestrator.handle_text_command("Use English")
        self.assertEqual(self.orchestrator.current_language, SupportedLanguage.ENGLISH)


if __name__ == "__main__":
    unittest.main()
