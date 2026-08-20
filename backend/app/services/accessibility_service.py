# backend/app/services/accessibility_service.py
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
NAV_DIR = ROOT / "AI Accessibility + Safe Path Recomendation"
for p in (str(ROOT), str(NAV_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from accessibility.accessibility_analyzer import AccessibilityAnalyzer
from accessibility.score_engine import AccessibilityScoreEngine
from models.route import Route
from backend.app.schemas.accessibility import AccessibilityAnalysisResponse


class AccessibilityService:
    def __init__(self):
        self.analyzer = AccessibilityAnalyzer()
        self.score_engine = AccessibilityScoreEngine()

    def analyze(self, latitude: float = None, longitude: float = None, polyline: str = None, radius: int = 150) -> AccessibilityAnalysisResponse:
        """Run accessibility evaluation for coordinates or polyline route."""
        if polyline:
            dummy_route = Route(
                distance_text="",
                distance_value=0,
                duration_text="",
                duration_value=0,
                summary="Route",
                polyline=polyline
            )
            access_data = self.analyzer.analyze(dummy_route, radius=radius)
        elif latitude is not None and longitude is not None:
            access_data = self.analyzer.analyze(latitude, longitude, radius=radius)
        else:
            raise ValueError("Either latitude & longitude or polyline must be provided.")

        score = self.score_engine.calculate(access_data)
        summary = self.score_engine.format_score_summary(access_data)

        return AccessibilityAnalysisResponse(
            footpath=access_data.footpath,
            crossing=access_data.crossing,
            crowd=access_data.crowd,
            construction=access_data.construction,
            drain=access_data.drain,
            traffic=access_data.traffic,
            score=score,
            summary=summary
        )
