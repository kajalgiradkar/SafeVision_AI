# tests/test_scene_confidence.py
"""
Unit tests for Scene Understanding Confidence, Soft Phrasing, Area Prioritization, and Stationary Filtering.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from camera.ai.decision_engine import DecisionEngine
from camera.ai.hazard_engine import HazardEngine


class TestSceneConfidenceAndPhrasing(unittest.TestCase):
    def setUp(self):
        self.decision = DecisionEngine()

    def test_low_confidence_filtering(self):
        # Detections below 0.50 must be completely filtered out
        detected = [
            {"name": "chair", "direction": "ahead", "distance": "close", "confidence": 0.42}
        ]
        sentence = self.decision.build_sentence(detected, ignore_memory=True)
        self.assertEqual(sentence, "Path ahead appears clear.")

    def test_medium_confidence_soft_phrasing_english(self):
        # Detections between 0.50 and 0.70 should use soft hedging phrasing
        detected = [
            {"name": "chair", "direction": "ahead", "distance": "close", "confidence": 0.62}
        ]
        sentence = self.decision.build_sentence(detected, ignore_memory=True, lang="en")
        self.assertIn("I may be seeing a chair", sentence)
        self.assertIn("close on your ahead", sentence)

    def test_high_confidence_direct_phrasing_english(self):
        # Detections >= 0.70 should use direct assertive phrasing
        detected = [
            {"name": "chair", "direction": "ahead", "distance": "close", "confidence": 0.88}
        ]
        sentence = self.decision.build_sentence(detected, ignore_memory=True, lang="en")
        self.assertIn("chair is close on your ahead", sentence)
        self.assertNotIn("I may be seeing", sentence)

    def test_medium_confidence_soft_phrasing_hindi(self):
        detected = [
            {"name": "कुर्सी", "direction": "ahead", "distance": "close", "confidence": 0.58}
        ]
        sentence = self.decision.build_sentence(detected, ignore_memory=True, lang="hi")
        self.assertIn("शायद", sentence)

    def test_bounding_box_area_prioritization(self):
        # Two non-hazard objects at equal distance, the larger one should be prioritized first
        detected = [
            {"name": "bottle", "direction": "left", "distance": "close", "confidence": 0.85, "box_area": 1200.0},
            {"name": "desk", "direction": "right", "distance": "close", "confidence": 0.85, "box_area": 85000.0}
        ]
        sentence = self.decision.build_sentence(detected, ignore_memory=True, lang="en")
        # Larger object (desk) should appear first in output
        desk_idx = sentence.find("desk")
        bottle_idx = sentence.find("bottle")
        self.assertLess(desk_idx, bottle_idx)


if __name__ == "__main__":
    unittest.main()
