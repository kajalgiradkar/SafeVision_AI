# tests/test_tts_queue_priority.py
"""
Unit tests for VoiceOutputManager Prioritized Queue, Preemption, and Cooldown Management.
"""
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import MagicMock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from multilingual.language_config import SupportedLanguage
from voice.output_manager import VoiceOutputManager, SpeechPriority, QueuedSpeechItem


class TestTTSQueuePriority(unittest.TestCase):
    def setUp(self):
        self.mock_tts = MagicMock()
        self.out_mgr = VoiceOutputManager(tts_engine=self.mock_tts)
        self.out_mgr._phrase_timestamps.clear()
        while not self.out_mgr._speech_queue.empty():
            try:
                self.out_mgr._speech_queue.get_nowait()
                self.out_mgr._speech_queue.task_done()
            except Exception:
                break

    def test_priority_levels_enum_ordering(self):
        self.assertLess(SpeechPriority.EMERGENCY, SpeechPriority.IMMEDIATE_HAZARD)
        self.assertLess(SpeechPriority.IMMEDIATE_HAZARD, SpeechPriority.NAVIGATION_INSTRUCTION)
        self.assertLess(SpeechPriority.NAVIGATION_INSTRUCTION, SpeechPriority.GENERAL_INFO)

    def test_speech_cooldown_suppression(self):
        # First call succeeds
        res1 = self.out_mgr.speak("Turn right in 100 meters", priority=SpeechPriority.NAVIGATION_INSTRUCTION)
        self.assertTrue(res1)

        # Immediate repeat should be suppressed by cooldown
        res2 = self.out_mgr.speak("Turn right in 100 meters", priority=SpeechPriority.NAVIGATION_INSTRUCTION)
        self.assertFalse(res2)

        # Forced repeat should bypass cooldown
        res3 = self.out_mgr.speak("Turn right in 100 meters", priority=SpeechPriority.NAVIGATION_INSTRUCTION, force=True)
        self.assertTrue(res3)

    def test_emergency_bypasses_cooldown(self):
        res1 = self.out_mgr.speak("Emergency activated", priority=SpeechPriority.EMERGENCY)
        self.assertTrue(res1)
        res2 = self.out_mgr.speak("Emergency activated", priority=SpeechPriority.EMERGENCY)
        self.assertTrue(res2)

    def test_preemption_flushes_lower_priority_queued_items(self):
        # Populate queue manually with lower-priority navigation items
        item_nav1 = QueuedSpeechItem(
            priority=int(SpeechPriority.NAVIGATION_INSTRUCTION),
            timestamp=time.time(),
            sequence_id=1,
            text="Continue straight for 300 meters",
            language=SupportedLanguage.ENGLISH
        )
        item_nav2 = QueuedSpeechItem(
            priority=int(SpeechPriority.GENERAL_INFO),
            timestamp=time.time(),
            sequence_id=2,
            text="General environment note",
            language=SupportedLanguage.ENGLISH
        )
        self.out_mgr._speech_queue.put(item_nav1)
        self.out_mgr._speech_queue.put(item_nav2)
        self.assertEqual(self.out_mgr._speech_queue.qsize(), 2)

        # Emergency preemption trigger
        self.out_mgr._preempt_lower_priority_speech()

        # Lower priority items should have been drained
        self.assertEqual(self.out_mgr._speech_queue.qsize(), 0)

    def test_preemption_preserves_other_emergency_items(self):
        # Hazard item should NOT be flushed
        hazard_item = QueuedSpeechItem(
            priority=int(SpeechPriority.IMMEDIATE_HAZARD),
            timestamp=time.time(),
            sequence_id=1,
            text="Warning! Vehicle approaching",
            language=SupportedLanguage.ENGLISH
        )
        nav_item = QueuedSpeechItem(
            priority=int(SpeechPriority.NAVIGATION_INSTRUCTION),
            timestamp=time.time(),
            sequence_id=2,
            text="Turn left in 50 meters",
            language=SupportedLanguage.ENGLISH
        )
        self.out_mgr._speech_queue.put(hazard_item)
        self.out_mgr._speech_queue.put(nav_item)
        self.assertEqual(self.out_mgr._speech_queue.qsize(), 2)

        self.out_mgr._preempt_lower_priority_speech()

        # Retained only the hazard item
        self.assertEqual(self.out_mgr._speech_queue.qsize(), 1)
        retained = self.out_mgr._speech_queue.get_nowait()
        self.assertEqual(retained.text, "Warning! Vehicle approaching")


if __name__ == "__main__":
    unittest.main()
