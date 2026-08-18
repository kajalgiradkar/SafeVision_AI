import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1] / "AI Accessibility + Safe Path Recomendation"
sys.path.insert(0, str(PROJECT_ROOT))

from accessibility.score_engine import AccessibilityScoreEngine


class AccessibilityScoreOutputTests(unittest.TestCase):
    def test_format_score_summary_contains_score(self):
        engine = AccessibilityScoreEngine()
        data = engine.get_default_accessibility_data()
        summary = engine.format_score_summary(data)

        self.assertIn("Accessibility Score", summary)
        self.assertIn("93", summary)


if __name__ == "__main__":
    unittest.main()
