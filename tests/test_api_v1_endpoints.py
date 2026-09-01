# tests/test_api_v1_endpoints.py
import sys
import io
import unittest
from pathlib import Path
from unittest.mock import MagicMock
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
from backend.app.services.scene_service import SceneService
from backend.app.services.navigation_service import NavigationService
from backend.app.api.v1.endpoints.scene import get_scene_service
from backend.app.api.v1.endpoints.navigation import get_navigation_service
from models.route import Route


class TestApiV1Endpoints(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(app)

    def test_health_v1_endpoint(self):
        response = self.client.get("/api/v1/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "ok")
        self.assertIn("SafeVision", data.get("service", ""))
        self.assertIn("version", data)
        self.assertIn("timestamp", data)

    def test_readiness_v1_endpoint(self):
        response = self.client.get("/api/v1/ready")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "ready")
        self.assertTrue(data["ready"])
        self.assertIn("dependencies", data)
        self.assertIn("navigation_service", data["dependencies"])

    def test_root_health_probe(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "ok")

    def test_location_reverse_geocode_v1_endpoint(self):
        response = self.client.get("/api/v1/location/reverse-geocode?latitude=21.1458&longitude=79.0882")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("address", data)
        self.assertIn("formatted_address", data)
        self.assertIn("city", data)
        self.assertIn("state", data)
        self.assertIn("country", data)
        self.assertEqual(data["city"], "Nagpur")


    def test_scene_analyze_v1_endpoint(self):
        mock_service = MagicMock(spec=SceneService)
        mock_service.analyze_frame.return_value = SceneAnalysisResponse(
            caption="A person walking near a car.",
            objects=[
                DetectedObject(name="car", direction="left", distance="close", hazard=True, center_x=120.0, center_y=240.0),
                DetectedObject(name="person", direction="ahead", distance="medium distance", hazard=False, center_x=320.0, center_y=240.0)
            ],
            warnings=["Warning! car is close on your left"],
            final_description="A person walking near a car."
        )

        app.dependency_overrides[get_scene_service] = lambda: mock_service

        img = np.zeros((100, 100, 3), dtype=np.uint8)
        _, img_encoded = cv2.imencode(".jpg", img)
        img_bytes = io.BytesIO(img_encoded.tobytes())

        response = self.client.post(
            "/api/v1/scene/analyze",
            files={"file": ("frame.jpg", img_bytes, "image/jpeg")}
        )

        app.dependency_overrides.pop(get_scene_service, None)

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["caption"], "A person walking near a car.")
        self.assertEqual(len(data["objects"]), 2)
        self.assertEqual(len(data["warnings"]), 1)
        self.assertEqual(data["final_description"], "A person walking near a car.")

    def test_navigation_routes_v1_endpoint(self):
        nav_service = NavigationService()
        nav_service.geocoder = MagicMock()
        nav_service.geocoder.get_coordinates.return_value = (21.1523, 79.0882, "Nagpur Station")
        nav_service.geocoder.get_address.return_value = "Sitabuldi, Nagpur"

        route_1 = Route("1.0 km", 1000, "12 mins", 720, "Highway A", "")
        route_2 = Route("1.3 km", 1300, "15 mins", 900, "Park Lane", "")
        nav_service.directions = MagicMock()
        nav_service.directions.get_routes.return_value = [route_1, route_2]

        nav_service.analyzer = MagicMock()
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
        response = self.client.post("/api/v1/navigation/routes", json=payload)
        app.dependency_overrides.pop(get_navigation_service, None)

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data["routes"]), 2)
        self.assertEqual(data["recommended_route_id"], 2)
        self.assertTrue(data["routes"][1]["recommended"])
        self.assertIn("steps", data["routes"][0])

    def test_navigation_lifecycle_v1_endpoints(self):
        # 1. Start navigation
        start_res = self.client.post("/api/v1/navigation/start", json={"route_id": 1, "destination_address": "Nagpur Station"})
        self.assertEqual(start_res.status_code, 200)
        start_data = start_res.json()
        self.assertIn("event", start_data)
        self.assertIn("instruction", start_data)
        self.assertIn("total_steps", start_data)

        # 2. Update location
        update_res = self.client.post("/api/v1/navigation/update", json={"latitude": 21.1458, "longitude": 79.0882})
        self.assertEqual(update_res.status_code, 200)
        update_data = update_res.json()
        self.assertIn("instruction", update_data)
        self.assertIn("distance_remaining_total", update_data)

        # 3. Status
        status_res = self.client.get("/api/v1/navigation/status")
        self.assertEqual(status_res.status_code, 200)

        # 4. Stop
        stop_res = self.client.post("/api/v1/navigation/stop")
        self.assertEqual(stop_res.status_code, 200)
        self.assertEqual(stop_res.json()["status"], "stopped")

        # 5. Reset
        reset_res = self.client.post("/api/v1/navigation/reset")
        self.assertEqual(reset_res.status_code, 200)
        self.assertEqual(reset_res.json()["status"], "reset")

    def test_emergency_lifecycle_v1_endpoints(self):
        # 1. Activate
        res_act = self.client.post("/api/v1/emergency/activate", json={"source": "api", "require_confirmation": True})
        self.assertEqual(res_act.status_code, 200)

        # 2. Status
        res_stat = self.client.get("/api/v1/emergency/status")
        self.assertEqual(res_stat.status_code, 200)

        # 3. Confirm without contact should fail (400)
        res_fail = self.client.post("/api/v1/emergency/confirm", json={})
        self.assertEqual(res_fail.status_code, 400)

        # 4. Confirm with Android payload containing selected contact
        res_conf = self.client.post(
            "/api/v1/emergency/confirm",
            json={
                "latitude": 21.1458,
                "longitude": 79.0882,
                "address": "Sitabuldi, Nagpur",
                "contact_name": "Family Member",
                "contact_number": "+919876543210"
            }
        )
        self.assertEqual(res_conf.status_code, 200)
        data_conf = res_conf.json()
        self.assertEqual(data_conf["status"], "activated")
        self.assertEqual(data_conf["contact_name"], "Family Member")
        self.assertEqual(data_conf["contact_number"], "******3210")

        # 5. Cancel
        res_canc = self.client.post("/api/v1/emergency/cancel", json={"reason": "test_completed"})
        self.assertEqual(res_canc.status_code, 200)
        self.assertEqual(res_canc.json()["status"], "cancelled")


if __name__ == "__main__":
    unittest.main()

