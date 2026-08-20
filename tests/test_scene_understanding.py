import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from camera.ai.caption_formatter import CaptionFormatter
from camera.ai.scene_fusion import SceneFusion
from camera.ai.priority_engine import PriorityEngine
from camera.ai.hazard_engine import HazardEngine
from camera.ai.decision_engine import DecisionEngine
from camera.ai.memory_engine import MemoryEngine
from camera.navigation.direction import DirectionDetector
from camera.navigation.distance import DistanceEstimator


class TestCaptionFormatter(unittest.TestCase):
    def test_empty_caption(self):
        result = CaptionFormatter.format("")
        self.assertEqual(result, "Unable to understand the scene.")

    def test_strip_and_capitalize(self):
        result = CaptionFormatter.format("  a dog walking on a sidewalk  ")
        self.assertEqual(result, "A dog walking on a sidewalk.")

    def test_already_capitalized_with_period(self):
        result = CaptionFormatter.format("A busy street.")
        self.assertEqual(result, "A busy street.")


class TestSceneFusion(unittest.TestCase):
    def setUp(self):
        self.fusion = SceneFusion()

    def test_fuse_with_string_list(self):
        caption = "a person walking on the sidewalk."
        detected_names = ["person", "car", "dog"]
        result = self.fusion.fuse(caption, detected_names)

        # 'person' is already in the caption; 'car' and 'dog' should be listed in nearby objects
        self.assertIn("a person walking on the sidewalk.", result)
        self.assertIn("Detected nearby objects: car, dog.", result)

    def test_fuse_with_dict_list(self):
        caption = "a room with a chair"
        detected_dicts = [{"name": "chair"}, {"name": "car"}, {"name": "bus"}]
        result = self.fusion.fuse(caption, detected_dicts)

        self.assertIn("a room with a chair", result)
        self.assertIn("Detected nearby objects: car, bus.", result)

    def test_fuse_empty_caption(self):
        result = self.fusion.fuse("", ["car"])
        self.assertTrue(result.startswith("The surroundings could not be understood."))
        self.assertIn("Detected nearby objects: car.", result)

    def test_fuse_no_missing_objects(self):
        caption = "a cat and a dog"
        result = self.fusion.fuse(caption, ["cat", "dog"])
        self.assertEqual(result, "a cat and a dog")


class TestHazardAndPriorityEngine(unittest.TestCase):
    def setUp(self):
        self.hazard = HazardEngine()
        self.priority = PriorityEngine()

    def test_hazard_detection(self):
        self.assertTrue(self.hazard.is_hazard("car"))
        self.assertTrue(self.hazard.is_hazard("stairs"))
        self.assertFalse(self.hazard.is_hazard("bottle"))
        self.assertFalse(self.hazard.is_hazard("book"))

    def test_priority_sorting(self):
        items = ["bottle", "car", "book", "person"]
        prioritized = self.priority.prioritize(items)
        # 'car' and 'person' are in IMPORTANT, so they should come before 'bottle' and 'book'
        self.assertEqual(prioritized[:2], ["car", "person"])
        self.assertEqual(prioritized[2:], ["bottle", "book"])


class TestNavigationMath(unittest.TestCase):
    def setUp(self):
        self.direction = DirectionDetector()
        self.distance = DistanceEstimator()

    def test_direction_classification(self):
        frame_width = 300
        # left < 100, right > 200, ahead between 100 and 200
        self.assertEqual(self.direction.get_direction(50, frame_width), "left")
        self.assertEqual(self.direction.get_direction(150, frame_width), "ahead")
        self.assertEqual(self.direction.get_direction(250, frame_width), "right")

    def test_distance_classification(self):
        self.assertEqual(self.distance.get_distance_label(0.8), "very close")
        self.assertEqual(self.distance.get_distance_label(0.6), "close")
        self.assertEqual(self.distance.get_distance_label(0.4), "medium distance")
        self.assertEqual(self.distance.get_distance_label(0.2), "far")


class TestDecisionEngine(unittest.TestCase):
    def setUp(self):
        self.decision = DecisionEngine()

    def test_build_sentence_hazard(self):
        detected = [
            {"name": "car", "direction": "left", "distance": "close"},
            {"name": "chair", "direction": "ahead", "distance": "far"}
        ]
        sentence = self.decision.build_sentence(detected, ignore_memory=True)
        self.assertIn("Warning! car is close on your left", sentence)
        self.assertIn("chair is far on your ahead", sentence)


if __name__ == "__main__":
    unittest.main()
