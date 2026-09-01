# tests/test_multilingual.py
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
from multilingual.language_config import (
    SupportedLanguage,
    normalize_language,
    get_supported_languages,
    LANGUAGE_REGISTRY,
)
from multilingual.language_detector import LanguageDetector
from multilingual.response_localizer import ResponseLocalizer
from multilingual.multilingual_tts import MultilingualTTS
from voice.command_manager import VoiceCommandManager, CommandType
from voice.output_manager import VoiceOutputManager, SpeechPriority
from voice.orchestrator import SafeVisionOrchestrator, AssistantState
from emergency.emergency_service import EmergencyService
from emergency.emergency_event import EmergencyLocation
from backend.app.schemas.navigation import RouteSearchResponse, RouteItem


class TestLanguageConfigAndDetector(unittest.TestCase):
    def test_normalize_language(self):
        self.assertEqual(normalize_language("en"), SupportedLanguage.ENGLISH)
        self.assertEqual(normalize_language("en-IN"), SupportedLanguage.ENGLISH)
        self.assertEqual(normalize_language("English"), SupportedLanguage.ENGLISH)

        self.assertEqual(normalize_language("hi"), SupportedLanguage.HINDI)
        self.assertEqual(normalize_language("hi-IN"), SupportedLanguage.HINDI)
        self.assertEqual(normalize_language("hindi"), SupportedLanguage.HINDI)
        self.assertEqual(normalize_language("हिंदी"), SupportedLanguage.HINDI)

        self.assertEqual(normalize_language("mr"), SupportedLanguage.MARATHI)
        self.assertEqual(normalize_language("mr-IN"), SupportedLanguage.MARATHI)
        self.assertEqual(normalize_language("marathi"), SupportedLanguage.MARATHI)
        self.assertEqual(normalize_language("मराठी"), SupportedLanguage.MARATHI)

    def test_language_detector_devanagari(self):
        # Hindi phrases
        self.assertEqual(LanguageDetector.detect("आगे क्या है?"), SupportedLanguage.HINDI)
        self.assertEqual(LanguageDetector.detect("मदद करो"), SupportedLanguage.HINDI)
        self.assertEqual(LanguageDetector.detect("मैं कहाँ हूँ?"), SupportedLanguage.HINDI)

        # Marathi phrases
        self.assertEqual(LanguageDetector.detect("पुढे काय आहे?"), SupportedLanguage.MARATHI)
        self.assertEqual(LanguageDetector.detect("मदत करा"), SupportedLanguage.MARATHI)
        self.assertEqual(LanguageDetector.detect("मी कुठे आहे?"), SupportedLanguage.MARATHI)
        self.assertEqual(LanguageDetector.detect("मराठीत बोला"), SupportedLanguage.MARATHI)
        self.assertEqual(LanguageDetector.detect("नागपूर स्टेशन कडे चला"), SupportedLanguage.MARATHI)

    def test_language_detector_roman(self):
        # Hindi Roman phrases
        self.assertEqual(LanguageDetector.detect("Main kahan hun"), SupportedLanguage.HINDI)
        self.assertEqual(LanguageDetector.detect("Meri location kya hai"), SupportedLanguage.HINDI)
        self.assertEqual(LanguageDetector.detect("Madad karo"), SupportedLanguage.HINDI)
        self.assertEqual(LanguageDetector.detect("Mujhe rasta batao"), SupportedLanguage.HINDI)
        self.assertEqual(LanguageDetector.detect("Mujhe Amravati Railway Station le chalo"), SupportedLanguage.HINDI)

        # Marathi Roman phrases
        self.assertEqual(LanguageDetector.detect("Mi kuthe aahe"), SupportedLanguage.MARATHI)
        self.assertEqual(LanguageDetector.detect("Majhi location kay aahe"), SupportedLanguage.MARATHI)
        self.assertEqual(LanguageDetector.detect("Madat kara"), SupportedLanguage.MARATHI)
        self.assertEqual(LanguageDetector.detect("Mala rasta dakhva"), SupportedLanguage.MARATHI)
        self.assertEqual(LanguageDetector.detect("Mala Nagpur Railway Station kade chala"), SupportedLanguage.MARATHI)

    def test_language_detector_english_default(self):
        self.assertEqual(LanguageDetector.detect("Where am I?"), SupportedLanguage.ENGLISH)
        self.assertEqual(LanguageDetector.detect("Describe surroundings"), SupportedLanguage.ENGLISH)
        self.assertEqual(LanguageDetector.detect("Navigate to Nagpur Station"), SupportedLanguage.ENGLISH)


class TestResponseLocalizer(unittest.TestCase):
    def test_localize_greetings_and_emergencies(self):
        for lang in [SupportedLanguage.ENGLISH, SupportedLanguage.HINDI, SupportedLanguage.MARATHI]:
            welcome = ResponseLocalizer.localize("welcome", lang)
            self.assertTrue(len(welcome) > 0)

            em_prompt = ResponseLocalizer.localize("emergency_prompt", lang)
            self.assertTrue(len(em_prompt) > 0)

            em_active = ResponseLocalizer.localize("emergency_activated", lang)
            self.assertTrue(len(em_active) > 0)

    def test_localize_hazard_warning(self):
        # English
        en_hazard = ResponseLocalizer.localize_hazard("car", "left", "close", SupportedLanguage.ENGLISH)
        self.assertIn("car", en_hazard.lower())
        self.assertIn("left", en_hazard.lower())

        # Hindi
        hi_hazard = ResponseLocalizer.localize_hazard("car", "left", "close", SupportedLanguage.HINDI)
        self.assertIn("कार", hi_hazard)
        self.assertIn("बाईं", hi_hazard)

        # Marathi
        mr_hazard = ResponseLocalizer.localize_hazard("car", "left", "close", SupportedLanguage.MARATHI)
        self.assertIn("गाडी", mr_hazard)
        self.assertIn("डावीकडे", mr_hazard)

    def test_defensive_html_and_entity_cleaning(self):
        raw_html = "<b>Turn right</b> onto <b>Wardha Road</b>"
        self.assertEqual(ResponseLocalizer.clean_navigation_instruction(raw_html), "Turn right onto Wardha Road")

        raw_entities = "<div>Head east</div><p>on Main St</p> &amp; continue to &quot;Station&quot; &#39;Rd&#39;"
        cleaned_ent = ResponseLocalizer.clean_navigation_instruction(raw_entities)
        self.assertEqual(cleaned_ent, 'Head east on Main St & continue to "Station" \'Rd\'')

        raw_clutter = "<b>Turn right</b> onto Wardha Road/NH44. Pass by Haldirams on the left. Destination will be on the right."
        self.assertEqual(ResponseLocalizer.clean_navigation_instruction(raw_clutter), "Turn right onto Wardha Road")

        raw_duplicate = "Turn turn right onto the the road"
        self.assertEqual(ResponseLocalizer.clean_navigation_instruction(raw_duplicate), "Turn right onto the road")

    def test_voice_output_clarity_formatting(self):
        en_app = ResponseLocalizer.localize_navigation_approach(50, "Turn right onto Wardha Road", SupportedLanguage.ENGLISH)
        self.assertEqual(en_app, "In 50 meters, turn right onto Wardha Road.")

        hi_app = ResponseLocalizer.localize_navigation_approach(50, "वर्धा रोड पर दाईं ओर मुड़ें", SupportedLanguage.HINDI)
        self.assertEqual(hi_app, "50 मीटर में, वर्धा रोड पर दाईं ओर मुड़ें।")

        mr_app = ResponseLocalizer.localize_navigation_approach(50, "वर्धा रोडवर उजवीकडे वळा", SupportedLanguage.MARATHI)
        self.assertEqual(mr_app, "50 मीटरमध्ये, वर्धा रोडवर उजवीकडे वळा.")


class TestMultilingualVoiceCommands(unittest.TestCase):
    def setUp(self):
        self.cmd_mgr = VoiceCommandManager()

    def test_language_switch_commands(self):
        cmd_hi = self.cmd_mgr.parse_command("हिंदी में बोलो")
        self.assertEqual(cmd_hi.command_type, CommandType.LANGUAGE_SWITCH)
        self.assertEqual(cmd_hi.target_language, SupportedLanguage.HINDI)

        cmd_mr = self.cmd_mgr.parse_command("मराठीत बोला")
        self.assertEqual(cmd_mr.command_type, CommandType.LANGUAGE_SWITCH)
        self.assertEqual(cmd_mr.target_language, SupportedLanguage.MARATHI)

        cmd_en = self.cmd_mgr.parse_command("Use English")
        self.assertEqual(cmd_en.command_type, CommandType.LANGUAGE_SWITCH)
        self.assertEqual(cmd_en.target_language, SupportedLanguage.ENGLISH)

    def test_hindi_commands(self):
        # Navigation standard & लेकर चलो variants
        cmd_nav = self.cmd_mgr.parse_command("नागपुर रेलवे स्टेशन का रास्ता बताओ")
        self.assertEqual(cmd_nav.command_type, CommandType.NAVIGATION)
        self.assertEqual(cmd_nav.destination, "नागपुर रेलवे स्टेशन")

        # Regression: लेकर चलो / ले चलो variants
        cmd_bus = self.cmd_mgr.parse_command("मुझे नागपुर बस स्टैंड लेकर चलो")
        self.assertEqual(cmd_bus.command_type, CommandType.NAVIGATION)
        self.assertEqual(cmd_bus.destination, "नागपुर बस स्टैंड")

        cmd_train = self.cmd_mgr.parse_command("मुझे नागपुर रेलवे स्टेशन लेकर चलो")
        self.assertEqual(cmd_train.command_type, CommandType.NAVIGATION)
        self.assertEqual(cmd_train.destination, "नागपुर रेलवे स्टेशन")

        cmd_square = self.cmd_mgr.parse_command("मुझे छत्रपति चौक लेकर चलो")
        self.assertEqual(cmd_square.command_type, CommandType.NAVIGATION)
        self.assertEqual(cmd_square.destination, "छत्रपति चौक")

        cmd_short = self.cmd_mgr.parse_command("नागपुर बस स्टैंड लेकर चलो")
        self.assertEqual(cmd_short.command_type, CommandType.NAVIGATION)
        self.assertEqual(cmd_short.destination, "नागपुर बस स्टैंड")

        cmd_le = self.cmd_mgr.parse_command("मुझे नागपुर बस स्टैंड ले चलो")
        self.assertEqual(cmd_le.command_type, CommandType.NAVIGATION)
        self.assertEqual(cmd_le.destination, "नागपुर बस स्टैंड")

        # Emergency variants
        hindi_emergency_phrases = [
            "मदद करो", "मदद कर", "मदद करें", "बचाओ", "आपातकाल",
            "madad karo", "madad kar", "madad kare", "bachao"
        ]
        for phrase in hindi_emergency_phrases:
            cmd = self.cmd_mgr.parse_command(phrase)
            self.assertEqual(cmd.command_type, CommandType.EMERGENCY, f"Failed for Hindi emergency: {phrase}")

        # Confirmation variants
        hindi_confirm_phrases = [
            "पुष्टि करें", "पुष्टि कर", "पुष्टि करो", "हाँ", "हां", "भेजो", "भेज दो",
            "pushti kare", "pushti kar", "pushti karo", "haan", "bhejo", "bhej do"
        ]
        for phrase in hindi_confirm_phrases:
            cmd = self.cmd_mgr.parse_command(phrase)
            self.assertEqual(cmd.command_type, CommandType.CONFIRM, f"Failed for Hindi confirm: {phrase}")

        # Cancellation variants
        hindi_cancel_phrases = [
            "रद्द करें", "रद्द कर", "रद्द करो", "नहीं", "कैंसिल",
            "radd kare", "radd kar", "radd karo", "nahi", "cancel"
        ]
        for phrase in hindi_cancel_phrases:
            cmd = self.cmd_mgr.parse_command(phrase)
            self.assertEqual(cmd.command_type, CommandType.CANCEL, f"Failed for Hindi cancel: {phrase}")

        # Location & Scene
        cmd_loc = self.cmd_mgr.parse_command("मैं कहाँ हूँ?")
        self.assertEqual(cmd_loc.command_type, CommandType.LOCATION)

        cmd_scene = self.cmd_mgr.parse_command("आगे क्या है?")
        self.assertEqual(cmd_scene.command_type, CommandType.SCENE_DESCRIPTION)

        cmd_scene2 = self.cmd_mgr.parse_command("आसपास का बताओ")
        self.assertEqual(cmd_scene2.command_type, CommandType.SCENE_DESCRIPTION)

        # Stop & Repeat
        cmd_stop = self.cmd_mgr.parse_command("रुको")
        self.assertEqual(cmd_stop.command_type, CommandType.STOP)

        cmd_rep = self.cmd_mgr.parse_command("दोहराओ")
        self.assertEqual(cmd_rep.command_type, CommandType.REPEAT)

    def test_marathi_commands(self):
        # Navigation
        cmd_nav = self.cmd_mgr.parse_command("नागपूर रेल्वे स्टेशन चा रस्ता दाखवा")
        self.assertEqual(cmd_nav.command_type, CommandType.NAVIGATION)
        self.assertEqual(cmd_nav.destination, "नागपूर रेल्वे स्टेशन")

        cmd_nav2 = self.cmd_mgr.parse_command("नागपूर स्टेशन कडे चला")
        self.assertEqual(cmd_nav2.command_type, CommandType.NAVIGATION)
        self.assertEqual(cmd_nav2.destination, "नागपूर स्टेशन")

        # Emergency variants
        marathi_emergency_phrases = [
            "मदत करा", "मदत कर", "वाचवा", "आणीबाणी",
            "madat kara", "madat kar", "vachva", "aanibani"
        ]
        for phrase in marathi_emergency_phrases:
            cmd = self.cmd_mgr.parse_command(phrase)
            self.assertEqual(cmd.command_type, CommandType.EMERGENCY, f"Failed for Marathi emergency: {phrase}")

        # Confirmation variants
        marathi_confirm_phrases = [
            "पुष्टी करा", "पुष्टी कर", "होय", "पाठवा",
            "pushti kara", "pushti kar", "hoy", "pathva"
        ]
        for phrase in marathi_confirm_phrases:
            cmd = self.cmd_mgr.parse_command(phrase)
            self.assertEqual(cmd.command_type, CommandType.CONFIRM, f"Failed for Marathi confirm: {phrase}")

        # Cancellation variants
        marathi_cancel_phrases = [
            "रद्द करा", "रद्द कर", "नाही", "कॅन्सल",
            "radda kara", "radda kar", "nahi", "cancel"
        ]
        for phrase in marathi_cancel_phrases:
            cmd = self.cmd_mgr.parse_command(phrase)
            self.assertEqual(cmd.command_type, CommandType.CANCEL, f"Failed for Marathi cancel: {phrase}")

        # Location & Scene
        cmd_loc = self.cmd_mgr.parse_command("मी कुठे आहे?")
        self.assertEqual(cmd_loc.command_type, CommandType.LOCATION)

        cmd_scene = self.cmd_mgr.parse_command("पुढे काय आहे?")
        self.assertEqual(cmd_scene.command_type, CommandType.SCENE_DESCRIPTION)

        cmd_scene2 = self.cmd_mgr.parse_command("आसपासचे वर्णन करा")
        self.assertEqual(cmd_scene2.command_type, CommandType.SCENE_DESCRIPTION)

        # Stop & Repeat
        cmd_stop = self.cmd_mgr.parse_command("थांबा")
        self.assertEqual(cmd_stop.command_type, CommandType.STOP)

        cmd_rep = self.cmd_mgr.parse_command("पुन्हा सांगा")
        self.assertEqual(cmd_rep.command_type, CommandType.REPEAT)

    def test_hindi_roman_commands(self):
        # Location
        self.assertEqual(self.cmd_mgr.parse_command("Main kahan hun").command_type, CommandType.LOCATION)
        self.assertEqual(self.cmd_mgr.parse_command("main kaha hun").command_type, CommandType.LOCATION)
        self.assertEqual(self.cmd_mgr.parse_command("Meri location kya hai").command_type, CommandType.LOCATION)

        # Navigation
        cmd_nav_generic = self.cmd_mgr.parse_command("mujhe rasta batao")
        self.assertEqual(cmd_nav_generic.command_type, CommandType.NAVIGATION)
        self.assertIsNone(cmd_nav_generic.destination)

        cmd_nav_dest = self.cmd_mgr.parse_command("nagpur station ka rasta batao")
        self.assertEqual(cmd_nav_dest.command_type, CommandType.NAVIGATION)
        self.assertEqual(cmd_nav_dest.destination, "nagpur station")

        # Emergency
        self.assertEqual(self.cmd_mgr.parse_command("madad karo").command_type, CommandType.EMERGENCY)
        self.assertEqual(self.cmd_mgr.parse_command("madad kar").command_type, CommandType.EMERGENCY)
        self.assertEqual(self.cmd_mgr.parse_command("madad kare").command_type, CommandType.EMERGENCY)
        self.assertEqual(self.cmd_mgr.parse_command("bachao").command_type, CommandType.EMERGENCY)
        self.assertEqual(self.cmd_mgr.parse_command("emergency").command_type, CommandType.EMERGENCY)

        # Confirm & Cancel
        self.assertEqual(self.cmd_mgr.parse_command("confirm").command_type, CommandType.CONFIRM)
        self.assertEqual(self.cmd_mgr.parse_command("pushti kare").command_type, CommandType.CONFIRM)
        self.assertEqual(self.cmd_mgr.parse_command("pushti kar").command_type, CommandType.CONFIRM)
        self.assertEqual(self.cmd_mgr.parse_command("pushti karo").command_type, CommandType.CONFIRM)
        self.assertEqual(self.cmd_mgr.parse_command("haan").command_type, CommandType.CONFIRM)
        self.assertEqual(self.cmd_mgr.parse_command("bhejo").command_type, CommandType.CONFIRM)
        self.assertEqual(self.cmd_mgr.parse_command("bhej do").command_type, CommandType.CONFIRM)
        self.assertEqual(self.cmd_mgr.parse_command("cancel").command_type, CommandType.CANCEL)
        self.assertEqual(self.cmd_mgr.parse_command("radd kare").command_type, CommandType.CANCEL)
        self.assertEqual(self.cmd_mgr.parse_command("radd kar").command_type, CommandType.CANCEL)
        self.assertEqual(self.cmd_mgr.parse_command("radd karo").command_type, CommandType.CANCEL)
        self.assertEqual(self.cmd_mgr.parse_command("nahi").command_type, CommandType.CANCEL)

        # Stop & Repeat
        self.assertEqual(self.cmd_mgr.parse_command("ruko").command_type, CommandType.STOP)
        self.assertEqual(self.cmd_mgr.parse_command("navigation band karo").command_type, CommandType.STOP)
        self.assertEqual(self.cmd_mgr.parse_command("dobara bolo").command_type, CommandType.REPEAT)
        self.assertEqual(self.cmd_mgr.parse_command("phir se bolo").command_type, CommandType.REPEAT)

    def test_marathi_roman_commands(self):
        # Location
        self.assertEqual(self.cmd_mgr.parse_command("Mi kuthe aahe").command_type, CommandType.LOCATION)
        self.assertEqual(self.cmd_mgr.parse_command("maje sthan kay aahe").command_type, CommandType.LOCATION)
        self.assertEqual(self.cmd_mgr.parse_command("Majhi location kay aahe").command_type, CommandType.LOCATION)

        # Navigation
        cmd_nav_generic = self.cmd_mgr.parse_command("mala rasta dakhva")
        self.assertEqual(cmd_nav_generic.command_type, CommandType.NAVIGATION)
        self.assertIsNone(cmd_nav_generic.destination)

        cmd_nav_dest = self.cmd_mgr.parse_command("nagpur station kade chala")
        self.assertEqual(cmd_nav_dest.command_type, CommandType.NAVIGATION)
        self.assertEqual(cmd_nav_dest.destination, "nagpur station")

        # Emergency
        self.assertEqual(self.cmd_mgr.parse_command("madat kara").command_type, CommandType.EMERGENCY)
        self.assertEqual(self.cmd_mgr.parse_command("madat kar").command_type, CommandType.EMERGENCY)
        self.assertEqual(self.cmd_mgr.parse_command("vachva").command_type, CommandType.EMERGENCY)
        self.assertEqual(self.cmd_mgr.parse_command("aanibani").command_type, CommandType.EMERGENCY)

        # Confirm & Cancel
        self.assertEqual(self.cmd_mgr.parse_command("pushti kara").command_type, CommandType.CONFIRM)
        self.assertEqual(self.cmd_mgr.parse_command("pushti kar").command_type, CommandType.CONFIRM)
        self.assertEqual(self.cmd_mgr.parse_command("hoy").command_type, CommandType.CONFIRM)
        self.assertEqual(self.cmd_mgr.parse_command("pathva").command_type, CommandType.CONFIRM)
        self.assertEqual(self.cmd_mgr.parse_command("radda kara").command_type, CommandType.CANCEL)
        self.assertEqual(self.cmd_mgr.parse_command("radda kar").command_type, CommandType.CANCEL)
        self.assertEqual(self.cmd_mgr.parse_command("nahi").command_type, CommandType.CANCEL)

        # Stop & Repeat
        self.assertEqual(self.cmd_mgr.parse_command("thamba").command_type, CommandType.STOP)
        self.assertEqual(self.cmd_mgr.parse_command("punha sanga").command_type, CommandType.REPEAT)
        self.assertEqual(self.cmd_mgr.parse_command("parat bola").command_type, CommandType.REPEAT)

    def test_navigation_destination_preservation(self):
        # Preserve original case without arbitrary translation
        cmd1 = self.cmd_mgr.parse_command("mujhe Amravati Railway Station le chalo")
        self.assertEqual(cmd1.command_type, CommandType.NAVIGATION)
        self.assertEqual(cmd1.destination, "Amravati Railway Station")
        self.assertEqual(cmd1.detected_language, SupportedLanguage.HINDI)

        cmd2 = self.cmd_mgr.parse_command("Mala Nagpur Railway Station kade chala")
        self.assertEqual(cmd2.command_type, CommandType.NAVIGATION)
        self.assertEqual(cmd2.destination, "Nagpur Railway Station")
        self.assertEqual(cmd2.detected_language, SupportedLanguage.MARATHI)


class TestMultilingualOrchestrator(unittest.TestCase):
    def setUp(self):
        self.mock_tts = MagicMock(spec=MultilingualTTS)
        self.out_mgr = VoiceOutputManager(tts_engine=self.mock_tts)
        self.out_mgr._phrase_timestamps.clear()

        self.mock_nav = MagicMock()
        self.mock_emergency = EmergencyService()
        self.mock_emergency._get_current_location = MagicMock(return_value=EmergencyLocation(
            latitude=21.1458, longitude=79.0882, address="सीताबर्डी, नागपुर", is_available=True
        ))

        self.orchestrator = SafeVisionOrchestrator(
            output_manager=self.out_mgr,
            navigation_service=self.mock_nav,
            emergency_service=self.mock_emergency,
            default_language=SupportedLanguage.ENGLISH
        )

    def test_language_switching_workflow(self):
        # 1. Switch to Hindi
        res_hi = self.orchestrator.handle_text_command("हिंदी में बोलो")
        self.assertEqual(res_hi["status"], "language_switched")
        self.assertEqual(self.orchestrator.current_language, SupportedLanguage.HINDI)

        # 2. Query location in Hindi
        res_loc = self.orchestrator.handle_text_command("मैं कहाँ हूँ?")
        self.assertEqual(res_loc["status"], "location")
        self.assertIn("सीताबर्डी, नागपुर", res_loc["message"])

        # 3. Switch to Marathi
        res_mr = self.orchestrator.handle_text_command("मराठीत बोला")
        self.assertEqual(res_mr["status"], "language_switched")
        self.assertEqual(self.orchestrator.current_language, SupportedLanguage.MARATHI)

    def test_hindi_emergency_workflow(self):
        self.orchestrator.set_language(SupportedLanguage.HINDI)

        # Trigger emergency
        res_em = self.orchestrator.handle_text_command("मदद करो")
        self.assertEqual(res_em["status"], "confirmation_required")
        self.assertEqual(self.orchestrator.state, AssistantState.EMERGENCY_PENDING)
        self.assertIn("पुष्टि करें", res_em["message"])

        # Confirm in Hindi
        res_conf = self.orchestrator.handle_text_command("पुष्टि करें")
        self.assertEqual(res_conf["status"], "emergency_activated")
        self.assertEqual(self.orchestrator.state, AssistantState.EMERGENCY_ACTIVE)
        self.assertIn("सक्रिय", res_conf["message"])

    def test_hindi_emergency_workflow_madad_kar_pushti_kar(self):
        self.orchestrator.set_language(SupportedLanguage.HINDI)

        # 1. मदद कर -> confirmation_required
        res_em = self.orchestrator.handle_text_command("मदद कर")
        self.assertEqual(res_em["status"], "confirmation_required")
        self.assertEqual(self.orchestrator.state, AssistantState.EMERGENCY_PENDING)

        # 2. पुष्टि कर -> emergency_activated
        res_conf = self.orchestrator.handle_text_command("पुष्टि कर")
        self.assertEqual(res_conf["status"], "emergency_activated")
        self.assertEqual(self.orchestrator.state, AssistantState.EMERGENCY_ACTIVE)

    def test_marathi_emergency_workflow_madat_kar_pushti_kar(self):
        self.orchestrator.set_language(SupportedLanguage.MARATHI)

        # 1. मदत कर -> confirmation_required
        res_em = self.orchestrator.handle_text_command("मदत कर")
        self.assertEqual(res_em["status"], "confirmation_required")
        self.assertEqual(self.orchestrator.state, AssistantState.EMERGENCY_PENDING)

        # 2. पुष्टी कर -> emergency_activated
        res_conf = self.orchestrator.handle_text_command("पुष्टी कर")
        self.assertEqual(res_conf["status"], "emergency_activated")
        self.assertEqual(self.orchestrator.state, AssistantState.EMERGENCY_ACTIVE)

    def test_marathi_emergency_cancellation(self):
        self.orchestrator.set_language(SupportedLanguage.MARATHI)

        # Trigger emergency
        self.orchestrator.handle_text_command("आणीबाणी")
        self.assertEqual(self.orchestrator.state, AssistantState.EMERGENCY_PENDING)

        # Cancel in Marathi
        res_canc = self.orchestrator.handle_text_command("रद्द करा")
        self.assertEqual(res_canc["status"], "emergency_cancelled")
        self.assertEqual(self.orchestrator.state, AssistantState.IDLE)
        self.assertIn("रद्द", res_canc["message"])

    def test_hindi_roman_emergency_workflow(self):
        self.orchestrator.set_language(SupportedLanguage.HINDI)

        # Trigger emergency with Roman Hindi
        res_em = self.orchestrator.handle_text_command("madad karo")
        self.assertEqual(res_em["status"], "confirmation_required")
        self.assertEqual(self.orchestrator.state, AssistantState.EMERGENCY_PENDING)

        # Confirm with Roman Hindi
        res_conf = self.orchestrator.handle_text_command("bhejo")
        self.assertEqual(res_conf["status"], "emergency_activated")
        self.assertEqual(self.orchestrator.state, AssistantState.EMERGENCY_ACTIVE)

    def test_marathi_roman_emergency_workflow(self):
        self.orchestrator.set_language(SupportedLanguage.MARATHI)

        # Trigger emergency with Roman Marathi
        res_em = self.orchestrator.handle_text_command("aanibani")
        self.assertEqual(res_em["status"], "confirmation_required")
        self.assertEqual(self.orchestrator.state, AssistantState.EMERGENCY_PENDING)

        # Cancel with Roman Marathi
        res_canc = self.orchestrator.handle_text_command("radda kara")
        self.assertEqual(res_canc["status"], "emergency_cancelled")
        self.assertEqual(self.orchestrator.state, AssistantState.IDLE)

    def test_roman_navigation_workflow(self):
        self.mock_nav.search_routes.return_value = RouteSearchResponse(
            origin_address="Nagpur Center",
            destination_address="Amravati Railway Station",
            routes=[
                RouteItem(
                    route_id=1, summary="Highway 6", distance="150 km", duration="2 hours",
                    distance_meters=150000, duration_seconds=7200, accessibility_score=90,
                    features={"footpath": True}, recommended=True
                )
            ],
            recommended_route_id=1,
            recommendation_message="Route 1 is recommended."
        )

        res = self.orchestrator.handle_text_command("mujhe Amravati Railway Station le chalo")
        self.assertEqual(res["status"], "navigating")
        self.assertEqual(self.orchestrator.state, AssistantState.NAVIGATING)
        self.assertEqual(res["destination"], "Amravati Railway Station")
        self.assertEqual(self.orchestrator.current_language, SupportedLanguage.HINDI)

    def test_auto_language_propagation_to_tts_and_response(self):
        # 1. Start from default English
        self.orchestrator.set_language(SupportedLanguage.ENGLISH)
        self.mock_tts.reset_mock()
        self.out_mgr._phrase_timestamps.clear()

        # 2. Roman Hindi "Main kahan hun"
        res_hi_roman = self.orchestrator.handle_text_command("Main kahan hun")
        self.assertEqual(res_hi_roman["status"], "location")
        self.assertEqual(self.orchestrator.current_language, SupportedLanguage.HINDI)
        self.assertEqual(self.out_mgr.current_language, SupportedLanguage.HINDI)
        self.assertIn("आपकी वर्तमान लोकेशन", res_hi_roman["message"])
        self.mock_tts.speak.assert_called()
        self.assertEqual(self.mock_tts.speak.call_args[1]["language"], SupportedLanguage.HINDI)

        # 3. Roman Marathi "Mi kuthe aahe"
        self.mock_tts.reset_mock()
        self.out_mgr._phrase_timestamps.clear()
        res_mr_roman = self.orchestrator.handle_text_command("Mi kuthe aahe")
        self.assertEqual(res_mr_roman["status"], "location")
        self.assertEqual(self.orchestrator.current_language, SupportedLanguage.MARATHI)
        self.assertEqual(self.out_mgr.current_language, SupportedLanguage.MARATHI)
        self.assertIn("आपले सध्याचे स्थान", res_mr_roman["message"])
        self.mock_tts.speak.assert_called()
        self.assertEqual(self.mock_tts.speak.call_args[1]["language"], SupportedLanguage.MARATHI)

        # 4. Devanagari Hindi "मैं कहाँ हूँ?"
        self.mock_tts.reset_mock()
        self.out_mgr._phrase_timestamps.clear()
        res_hi_dev = self.orchestrator.handle_text_command("मैं कहाँ हूँ?")
        self.assertEqual(res_hi_dev["status"], "location")
        self.assertEqual(self.orchestrator.current_language, SupportedLanguage.HINDI)
        self.assertIn("आपकी वर्तमान लोकेशन", res_hi_dev["message"])
        self.mock_tts.speak.assert_called()
        self.assertEqual(self.mock_tts.speak.call_args[1]["language"], SupportedLanguage.HINDI)

        # 5. Devanagari Marathi "मी कुठे आहे?"
        self.mock_tts.reset_mock()
        self.out_mgr._phrase_timestamps.clear()
        res_mr_dev = self.orchestrator.handle_text_command("मी कुठे आहे?")
        self.assertEqual(res_mr_dev["status"], "location")
        self.assertEqual(self.orchestrator.current_language, SupportedLanguage.MARATHI)
        self.assertIn("आपले सध्याचे स्थान", res_mr_dev["message"])
        self.mock_tts.speak.assert_called()
        self.assertEqual(self.mock_tts.speak.call_args[1]["language"], SupportedLanguage.MARATHI)

        # 6. English "Where am I?"
        self.mock_tts.reset_mock()
        self.out_mgr._phrase_timestamps.clear()
        res_en = self.orchestrator.handle_text_command("Where am I?")
        self.assertEqual(res_en["status"], "location")
        self.assertEqual(self.orchestrator.current_language, SupportedLanguage.ENGLISH)
        self.assertIn("Your current location is", res_en["message"])
        self.mock_tts.speak.assert_called()
        self.assertEqual(self.mock_tts.speak.call_args[1]["language"], SupportedLanguage.ENGLISH)


class TestFastAPILanguageEndpoints(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_get_and_set_language_api(self):
        # 1. GET current language
        res_get = self.client.get("/api/language")
        self.assertEqual(res_get.status_code, 200)
        data_get = res_get.json()
        self.assertIn("supported_languages", data_get)
        self.assertEqual(len(data_get["supported_languages"]), 3)

        # 2. SET Hindi language
        res_set_hi = self.client.post("/api/language/set", json={"language": "hi-IN"})
        self.assertEqual(res_set_hi.status_code, 200)
        self.assertEqual(res_set_hi.json()["current_language"], "hi-IN")

        # 3. SET Marathi language
        res_set_mr = self.client.post("/api/language/set", json={"language": "marathi"})
        self.assertEqual(res_set_mr.status_code, 200)
        self.assertEqual(res_set_mr.json()["current_language"], "mr-IN")

        # 4. Invalid language
        res_inv = self.client.post("/api/language/set", json={"language": "klingon"})
        self.assertEqual(res_inv.status_code, 400)


if __name__ == "__main__":
    unittest.main()
