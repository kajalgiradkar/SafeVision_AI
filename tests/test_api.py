# tests/test_api.py
import sys
import io
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
import numpy as np
import cv2

ROOT = Path(__file__).resolve().parents[1]
NAV_ROOT = ROOT / "AI Accessibility + Safe Path Recomendation"
for p in (str(ROOT), str(NAV_ROOT)):
    if p in sys.path:
        sys.path.remove(p)
    sys.path.insert(0, p)

from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.schemas.scene import SceneAnalysisResponse, DetectedObject
from backend.app.schemas.safety_event import SafetyEvent
from backend.app.schemas.accessibility import AccessibilityAnalysisResponse
from backend.app.services.scene_service import SceneService
from backend.app.services.accessibility_service import AccessibilityService
from backend.app.services.navigation_service import NavigationService
from backend.app.api.v1.endpoints.scene import get_scene_service
from backend.app.api.v1.endpoints.accessibility import get_accessibility_service
from backend.app.api.v1.endpoints.navigation import get_navigation_service
from models.route import Route


class TestBackendAPI(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    # 1. Health Endpoint Test
    def test_health_endpoint(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["service"], "SafeVision AI")

    # 2. Scene Analyze Endpoint Tests
    def test_scene_analyze_success(self):
        mock_service = MagicMock(spec=SceneService)
        mock_service.analyze_frame.return_value = SceneAnalysisResponse(
            caption="A person walking near a car.",
            objects=[
                DetectedObject(name="car", direction="left", distance="close", hazard=True, center_x=120.0, center_y=240.0),
                DetectedObject(name="person", direction="ahead", distance="medium distance", hazard=False, center_x=320.0, center_y=240.0)
            ],
            warnings=["Warning! car is close on your left"],
            safety_events=[
                SafetyEvent(type="hazard", object="car", direction="left", distance="close", priority="high", message="Warning! car is close on your left")
            ],
            final_description="A person walking near a car."
        )

        app.dependency_overrides[get_scene_service] = lambda: mock_service

        # Create a dummy image in memory
        img = np.zeros((100, 100, 3), dtype=np.uint8)
        _, img_encoded = cv2.imencode(".jpg", img)
        img_bytes = io.BytesIO(img_encoded.tobytes())

        response = self.client.post(
            "/api/scene/analyze",
            files={"file": ("frame.jpg", img_bytes, "image/jpeg")}
        )

        app.dependency_overrides.pop(get_scene_service, None)

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["caption"], "A person walking near a car.")
        self.assertEqual(len(data["objects"]), 2)
        self.assertTrue(data["objects"][0]["hazard"])
        self.assertEqual(len(data["safety_events"]), 1)
        self.assertEqual(data["safety_events"][0]["object"], "car")

    def test_scene_analyze_invalid_content_type(self):
        text_file = io.BytesIO(b"Hello world")
        response = self.client.post(
            "/api/scene/analyze",
            files={"file": ("document.txt", text_file, "text/plain")}
        )
        self.assertEqual(response.status_code, 400)

    # 3. Accessibility Analyze Endpoint Tests
    def test_accessibility_analyze_coordinates_success(self):
        mock_service = MagicMock(spec=AccessibilityService)
        mock_service.analyze.return_value = AccessibilityAnalysisResponse(
            footpath=True,
            crossing="safe",
            crowd="low",
            construction=False,
            drain=False,
            traffic="low",
            score=100,
            summary="Accessibility Score: 100/100"
        )

        app.dependency_overrides[get_accessibility_service] = lambda: mock_service

        payload = {"latitude": 21.1458, "longitude": 79.0882, "radius": 150}
        response = self.client.post("/api/accessibility/analyze", json=payload)

        app.dependency_overrides.pop(get_accessibility_service, None)

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["footpath"])
        self.assertEqual(data["crossing"], "safe")
        self.assertEqual(data["score"], 100)

    def test_accessibility_analyze_invalid_coordinates(self):
        payload = {"latitude": 999.0, "longitude": 79.0882}
        response = self.client.post("/api/accessibility/analyze", json=payload)
        self.assertEqual(response.status_code, 400)

    def test_accessibility_analyze_missing_params(self):
        payload = {"radius": 150}
        response = self.client.post("/api/accessibility/analyze", json=payload)
        self.assertEqual(response.status_code, 400)

    # 4. Navigation Routes Endpoint Tests
    def test_navigation_routes_success(self):
        nav_service = NavigationService()

        # Mock geocoder and directions inside the service
        nav_service.geocoder = MagicMock()
        nav_service.geocoder.get_coordinates.return_value = (21.1523, 79.0882, "Nagpur Station")
        nav_service.geocoder.get_address.return_value = "Sitabuldi, Nagpur"

        route_1 = Route("1.0 km", 1000, "12 mins", 720, "Highway A", "")
        route_2 = Route("1.3 km", 1300, "15 mins", 900, "Park Lane", "")
        nav_service.directions = MagicMock()
        nav_service.directions.get_routes.return_value = [route_1, route_2]

        nav_service.analyzer = MagicMock()
        # Route 1 has low score, Route 2 has high score
        data_1 = MagicMock()
        data_1.to_dict.return_value = {"footpath": False, "crossing": "none", "crowd": "high", "construction": True, "drain": True, "traffic": "high"}
        data_2 = MagicMock()
        data_2.to_dict.return_value = {"footpath": True, "crossing": "safe", "crowd": "low", "construction": False, "drain": False, "traffic": "low"}
        nav_service.analyzer.analyze.side_effect = [data_1, data_2]

        app.dependency_overrides[get_navigation_service] = lambda: nav_service

        payload = {
            "origin": {"latitude": 21.1458, "longitude": 79.0882},
            "destination": "Nagpur Station"
        }
        response = self.client.post("/api/navigation/routes", json=payload)

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data["routes"]), 2)
        # Route 2 should be recommended because it has highest score (100)
        self.assertEqual(data["recommended_route_id"], 2)
        self.assertTrue(data["routes"][1]["recommended"])
        self.assertFalse(data["routes"][0]["recommended"])

        # Check navigation status after route search
        status_res = self.client.get("/api/navigation/status")
        self.assertEqual(status_res.status_code, 200)
        status_data = status_res.json()
        self.assertTrue(status_data["active"])
        self.assertEqual(status_data["destination"], "Nagpur Station")
        self.assertEqual(status_data["recommended_route"], 2)

        app.dependency_overrides.pop(get_navigation_service, None)

    def test_navigation_routes_unresolved_destination(self):
        nav_service = NavigationService()
        nav_service.geocoder = MagicMock()
        nav_service.geocoder.get_coordinates.return_value = (None, None, None)

        app.dependency_overrides[get_navigation_service] = lambda: nav_service

        payload = {
            "origin": {"latitude": 21.1458, "longitude": 79.0882},
            "destination": "NonExistentPlaceXYZ123"
        }
        response = self.client.post("/api/navigation/routes", json=payload)
        app.dependency_overrides.pop(get_navigation_service, None)

        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
