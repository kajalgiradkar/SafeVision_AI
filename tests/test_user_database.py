# tests/test_user_database.py
import unittest
import os
import tempfile
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.db.database import DatabaseManager, get_db


class TestUserDatabase(unittest.TestCase):

    def setUp(self):
        self.temp_db_file = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.temp_db_file.close()
        self.db = DatabaseManager(db_path=self.temp_db_file.name)
        app.dependency_overrides[get_db] = lambda: self.db
        self.client = TestClient(app)

    def tearDown(self):
        app.dependency_overrides.clear()
        if os.path.exists(self.temp_db_file.name):
            try:
                os.unlink(self.temp_db_file.name)
            except Exception:
                pass

    def test_upsert_and_get_user_profile(self):
        user_data = {
            "user_id": "usr_test_123",
            "full_name": "Kajal Giradkar",
            "phone_number": "+919876543210",
            "email": "kajal@example.com",
            "emergency_notes": "Visually Impaired",
            "preferred_language": "en-IN"
        }
        res = self.client.post("/api/v1/user/profile", json=user_data)
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["user_id"], "usr_test_123")
        self.assertEqual(body["full_name"], "Kajal Giradkar")
        self.assertEqual(body["phone_number"], "+919876543210")

        # Get by ID
        get_res = self.client.get("/api/v1/user/profile/usr_test_123")
        self.assertEqual(get_res.status_code, 200)
        self.assertEqual(get_res.json()["full_name"], "Kajal Giradkar")

    def test_emergency_confirm_with_user_name(self):
        confirm_payload = {
            "user_id": "usr_test_123",
            "user_name": "Kajal Giradkar",
            "contact_name": "Mom",
            "contact_number": "+919876543210",
            "latitude": 21.1458,
            "longitude": 79.0882,
            "address": "Nagpur Center"
        }
        res = self.client.post("/api/v1/emergency/confirm", json=confirm_payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "activated")
        self.assertEqual(data["user_name"], "Kajal Giradkar")
        self.assertIn("Kajal Giradkar", data["message"])


if __name__ == "__main__":
    unittest.main()
