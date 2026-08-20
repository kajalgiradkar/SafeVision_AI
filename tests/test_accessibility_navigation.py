import sys
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

ROOT = Path(__file__).resolve().parents[1]
NAV_ROOT = ROOT / "AI Accessibility + Safe Path Recomendation"

for p in (str(ROOT), str(NAV_ROOT)):
    if p in sys.path:
        sys.path.remove(p)
    sys.path.insert(0, p)

from accessibility.score_engine import AccessibilityScoreEngine
from accessibility.accessibility_data import AccessibilityData
from accessibility.accessibility_analyzer import AccessibilityAnalyzer
from accessibility.osm_service import OSMService
from models.route import Route


class TestAccessibilityScoreEngine(unittest.TestCase):
    def setUp(self):
        self.engine = AccessibilityScoreEngine()

    def test_maximum_score_calculation(self):
        # Best possible conditions:
        # Footpath=True (25), Crossing="safe" (20), Crowd="low" (15),
        # Construction=False (15), Drain=False (15), Traffic="low" (10) => 100
        best_data = {
            "footpath": True,
            "crossing": "safe",
            "crowd": "low",
            "construction": False,
            "drain": False,
            "traffic": "low"
        }
        score = self.engine.calculate(best_data)
        self.assertEqual(score, 100)

    def test_minimum_score_calculation(self):
        # Worst possible conditions:
        # Footpath=False (0), Crossing="none" (0), Crowd="high" (0),
        # Construction=True (0), Drain=True (0), Traffic="high" (0) => 0
        worst_data = {
            "footpath": False,
            "crossing": "none",
            "crowd": "high",
            "construction": True,
            "drain": True,
            "traffic": "high"
        }
        score = self.engine.calculate(worst_data)
        self.assertEqual(score, 0)

    def test_partial_and_moderate_scoring(self):
        data = {
            "footpath": True,       # 25
            "crossing": "moderate", # 10
            "crowd": "medium",      # 8
            "construction": False,  # 15
            "drain": False,         # 15
            "traffic": "medium"     # 5
        }                           # Total = 78
        score = self.engine.calculate(data)
        self.assertEqual(score, 78)

    def test_accessibility_data_object_compatibility(self):
        obj = AccessibilityData(
            footpath=True,
            crossing="safe",
            crowd="low",
            construction=False,
            drain=False,
            traffic="low"
        )
        score = self.engine.calculate(obj)
        self.assertEqual(score, 100)

    def test_score_range_clamping(self):
        # Even with weird data, score stays in [0, 100]
        empty_score = self.engine.calculate({})
        self.assertGreaterEqual(empty_score, 0)
        self.assertLessEqual(empty_score, 100)


class TestOSMConversionAndAnalyzer(unittest.TestCase):
    def setUp(self):
        self.analyzer = AccessibilityAnalyzer()

    def test_empty_osm_elements_handling(self):
        raw_osm = {"elements": []}
        data = self.analyzer.convert_osm_to_accessibility_data(raw_osm)
        self.assertIsInstance(data, AccessibilityData)
        self.assertFalse(data.footpath)
        self.assertEqual(data.crossing, "none")
        self.assertFalse(data.construction)

    def test_osm_api_failure_handling(self):
        data = self.analyzer.convert_osm_to_accessibility_data(None)
        self.assertIsInstance(data, AccessibilityData)
        self.assertFalse(data.footpath)
        self.assertEqual(data.traffic, "medium")

    def test_osm_feature_extraction(self):
        raw_osm = {
            "elements": [
                {"type": "way", "id": 1, "tags": {"highway": "footway", "footway": "sidewalk"}},
                {"type": "node", "id": 2, "tags": {"highway": "crossing", "crossing": "zebra"}},
                {"type": "way", "id": 3, "tags": {"highway": "residential"}}
            ]
        }
        data = self.analyzer.convert_osm_to_accessibility_data(raw_osm)
        self.assertTrue(data.footpath)
        self.assertEqual(data.crossing, "safe")
        self.assertEqual(data.traffic, "low")
        self.assertFalse(data.construction)
        self.assertFalse(data.drain)

    def test_osm_hazard_extraction(self):
        raw_osm = {
            "elements": [
                {"type": "way", "id": 1, "tags": {"highway": "construction"}},
                {"type": "way", "id": 2, "tags": {"waterway": "drain"}},
                {"type": "way", "id": 3, "tags": {"highway": "primary"}}
            ]
        }
        data = self.analyzer.convert_osm_to_accessibility_data(raw_osm)
        self.assertTrue(data.construction)
        self.assertTrue(data.drain)
        self.assertEqual(data.traffic, "high")


class TestRouteAnalysisAndComparison(unittest.TestCase):
    def setUp(self):
        self.engine = AccessibilityScoreEngine()

    def test_polyline_decoding_and_sampling(self):
        # Sample polyline representing (38.5, -120.2), (40.7, -120.95), (43.252, -126.453)
        sample_polyline = "_p~iF~ps|U_ulLnnqC_mqNvxq`@"
        route = Route(
            distance_text="1.5 km",
            distance_value=1500,
            duration_text="18 mins",
            duration_value=1080,
            summary="Main Ave",
            polyline=sample_polyline
        )
        coords = route.decode_polyline()
        self.assertEqual(len(coords), 3)
        self.assertAlmostEqual(coords[0][0], 38.5, places=2)
        self.assertAlmostEqual(coords[0][1], -120.2, places=2)

        samples = route.get_sample_coordinates(max_samples=2)
        self.assertLessEqual(len(samples), 2)

    def test_route_analysis_with_mock_osm(self):
        mock_osm = MagicMock()
        mock_osm.find_nearby_features.return_value = {
            "elements": [
                {"tags": {"highway": "footway"}},
                {"tags": {"crossing": "zebra"}}
            ]
        }
        analyzer = AccessibilityAnalyzer(osm_service=mock_osm)

        route = Route(
            distance_text="1.0 km",
            distance_value=1000,
            duration_text="12 mins",
            duration_value=720,
            summary="Park Walk",
            polyline="_p~iF~ps|U_ulLnnqC"
        )
        data = analyzer.analyze(route)
        score = self.engine.calculate(data)
        self.assertTrue(data.footpath)
        self.assertEqual(data.crossing, "safe")
        self.assertGreaterEqual(score, 70)

    def test_safest_route_selection_over_shortest(self):
        # Route A: Short (1.0 km, 10 min), but Low Accessibility (Broken road, construction, traffic)
        # Footpath=False (0), Crossing="none" (0), Construction=True (0), Drain=True (0), Traffic="high" (0), Crowd="high" (0) => 0
        data_a = AccessibilityData(footpath=False, crossing="none", crowd="high", construction=True, drain=True, traffic="high")
        score_a = self.engine.calculate(data_a) # 0

        # Route B: Longer (1.8 km, 22 min), but High Accessibility (Paved sidewalk, zebra crossing, low traffic)
        # Footpath=True (25), Crossing="safe" (20), Construction=False (15), Drain=False (15), Traffic="low" (10), Crowd="low" (15) => 100
        data_b = AccessibilityData(footpath=True, crossing="safe", crowd="low", construction=False, drain=False, traffic="low")
        score_b = self.engine.calculate(data_b) # 100

        route_a = Route("1.0 km", 1000, "10 mins", 600, "Highway Short", "")
        route_b = Route("1.8 km", 1800, "22 mins", 1320, "Park Trail Long", "")

        candidates = [
            {"index": 1, "route": route_a, "score": score_a, "data": data_a},
            {"index": 2, "route": route_b, "score": score_b, "data": data_b}
        ]

        ranked = sorted(
            candidates,
            key=lambda r: (r["score"], -r["route"].duration_value, -r["route"].distance_value),
            reverse=True
        )

        recommended = ranked[0]
        # Route B must be recommended despite being longer because it is much safer
        self.assertEqual(recommended["index"], 2)
        self.assertEqual(recommended["route"].summary, "Park Trail Long")
        self.assertEqual(recommended["score"], 100)


if __name__ == "__main__":
    unittest.main()
