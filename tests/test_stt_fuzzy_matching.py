# tests/test_stt_fuzzy_matching.py
"""
Unit tests for STT Normalization, Devanagari/Roman Fuzzy Matching, and Safe Voice Parsing.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from multilingual.stt_normalizer import STTNormalizer
from multilingual.language_config import SupportedLanguage
from voice.command_manager import VoiceCommandManager, CommandType


class TestSTTNormalizer(unittest.TestCase):
    def test_unicode_and_punctuation_normalization(self):
        raw = "  नमस्ते,   दुनिया!  "
        normalized = STTNormalizer.normalize(raw)
        self.assertEqual(normalized, "नमस्ते दुनिया")

    def test_spacing_repair_marathi(self):
        # Spacing repair for common Marathi compound phrases
        self.assertEqual(STTNormalizer.normalize("पुष्टीकर"), "पुष्टी कर")
        self.assertEqual(STTNormalizer.normalize("मदतकर"), "मदत कर")
        self.assertEqual(STTNormalizer.normalize("रद्दकरा"), "रद्द करा")

    def test_spacing_repair_hindi(self):
        # Spacing repair for common Hindi compound phrases
        self.assertEqual(STTNormalizer.normalize("मददकर"), "मदद कर")
        self.assertEqual(STTNormalizer.normalize("रद्दकरो"), "रद्द करो")
        self.assertEqual(STTNormalizer.normalize("मैकहाहू"), "मैं कहाँ हूँ")


    def test_devanagari_character_harmonization(self):
        self.assertEqual(STTNormalizer.normalize("मे कहा हू"), "मैं कहाँ हूँ")

    def test_fuzzy_similarity_and_matching(self):
        candidates = ["navigate to sitabuldi", "emergency alert", "confirm action"]
        match, conf, level = STTNormalizer.fuzzy_match_command("navigate sitabuldi", candidates)
        self.assertEqual(match, "navigate to sitabuldi")
        self.assertGreater(conf, 0.80)
        self.assertEqual(level, "HIGH")


class TestFuzzyCommandParsing(unittest.TestCase):
    def setUp(self):
        self.cmd_mgr = VoiceCommandManager()

    def test_marathi_navigation_destinations(self):
        cmd = self.cmd_mgr.parse_command("मला छत्रपती चौकला जायचं आहे")
        self.assertEqual(cmd.command_type, CommandType.NAVIGATION)
        self.assertEqual(cmd.destination, "छत्रपती चौक")
        self.assertEqual(cmd.detected_language, SupportedLanguage.MARATHI)
        self.assertEqual(cmd.confidence_level, "HIGH")

    def test_hindi_navigation_destinations(self):
        cmd = self.cmd_mgr.parse_command("मुझे छत्रपती चौक जाना है")
        self.assertEqual(cmd.command_type, CommandType.NAVIGATION)
        self.assertEqual(cmd.destination, "छत्रपती चौक")
        self.assertEqual(cmd.detected_language, SupportedLanguage.HINDI)
        self.assertEqual(cmd.confidence_level, "HIGH")

    def test_roman_hindi_navigation(self):
        cmd = self.cmd_mgr.parse_command("Nagpur station le chalo")
        self.assertEqual(cmd.command_type, CommandType.NAVIGATION)
        self.assertEqual(cmd.destination, "Nagpur station")
        self.assertEqual(cmd.detected_language, SupportedLanguage.HINDI)

    def test_marathi_confirmation_missing_space(self):
        cmd = self.cmd_mgr.parse_command("पुष्टीकर")
        self.assertEqual(cmd.command_type, CommandType.CONFIRM)
        self.assertEqual(cmd.detected_language, SupportedLanguage.MARATHI)

    def test_hindi_emergency_missing_space(self):
        cmd = self.cmd_mgr.parse_command("मददकर")
        self.assertEqual(cmd.command_type, CommandType.EMERGENCY)
        self.assertEqual(cmd.detected_language, SupportedLanguage.HINDI)

    def test_safety_gating_on_low_confidence_emergency(self):
        # A gibberish command should not trigger dangerous Emergency command
        cmd = self.cmd_mgr.parse_command("something completely different random text")
        self.assertNotEqual(cmd.command_type, CommandType.EMERGENCY)


if __name__ == "__main__":
    unittest.main()
