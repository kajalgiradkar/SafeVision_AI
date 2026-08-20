import sys
import unittest
import numpy as np
import cv2
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) in sys.path:
    sys.path.remove(str(ROOT))
sys.path.insert(0, str(ROOT))
if "speech" in sys.modules and not hasattr(sys.modules["speech"], "speech_manager"):
    del sys.modules["speech"]

from camera.ai.object_detector import detect
from camera.ai.depth_estimator import DepthEstimator
from camera.ai.scene_fusion import SceneFusion
from camera.ai.caption_formatter import CaptionFormatter
from camera.navigation.distance import DistanceEstimator
from camera.navigation.direction import DirectionDetector
from speech.speech_manager import SpeechManager
from speech.tts import TextToSpeech
from camera.webcam import open_camera


class TestPipelineRuntime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Create a synthetic 480x640x3 image (black background with a white rectangle)
        cls.frame = np.zeros((480, 640, 3), dtype=np.uint8)
        cv2.rectangle(cls.frame, (100, 100), (300, 400), (255, 255, 255), -1)

    def test_yolo_detection_runtime(self):
        annotated_frame, detected = detect(self.frame)
        self.assertIsNotNone(annotated_frame)
        self.assertIsInstance(detected, list)
        self.assertEqual(annotated_frame.shape, (480, 640, 3))

    def test_midas_depth_runtime(self):
        depth_estimator = DepthEstimator()
        depth_map = depth_estimator.estimate_depth(self.frame)
        self.assertIsNotNone(depth_map)
        self.assertEqual(depth_map.shape, (480, 640))

    def test_tts_runtime(self):
        tts = TextToSpeech()
        self.assertIsNotNone(tts)
        # Should not raise exception
        tts.speak("Test voice output")

    def test_caption_formatter_and_fusion_runtime(self):
        formatter = CaptionFormatter()
        caption = formatter.format("a living room with a couch")
        fusion = SceneFusion()
        result = fusion.fuse(caption, ["chair", "table"])
        self.assertIn("A living room with a couch.", result)
        self.assertIn("Detected nearby objects: chair, table.", result)

    def test_camera_check(self):
        cap = open_camera()
        # Report camera availability without failing if headless/no physical camera attached
        if cap is None or not cap.isOpened():
            print("\n[NOTE] Physical webcam not accessible or opened in this session.")
        else:
            print("\n[NOTE] Physical webcam successfully opened.")
            ret, frame = cap.read()
            self.assertTrue(ret)
            cap.release()


if __name__ == "__main__":
    unittest.main()
