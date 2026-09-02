# tests/test_text_number_reader.py
import io
import unittest
import numpy as np
import cv2
from PIL import Image
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services.text_reader_service import TextReaderService, normalize_devanagari


def create_test_image(width=400, height=200, text=None):
    """Generate in-memory JPEG test image."""
    img = np.full((height, width, 3), (255, 255, 255), dtype=np.uint8)
    if text:
        cv2.putText(img, text, (30, height // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2)
    buf = io.BytesIO()
    pil_img = Image.fromarray(img)
    pil_img.save(buf, format="JPEG")
    buf.seek(0)
    return buf.getvalue()


class TestTextReaderService(unittest.TestCase):
    def setUp(self):
        self.service = TextReaderService()

    def test_devanagari_digit_normalization(self):
        """Devanagari numerals (०-९) must map to standard ASCII digits (0-9)."""
        raw = "कमरा नंबर २०४, मूल्य ₹५००, दिनांक १२/०५/२०२४"
        normalized = normalize_devanagari(raw)
        self.assertIn("204", normalized)
        self.assertIn("500", normalized)
        self.assertIn("12/05/2024", normalized)

    def test_number_categorization_price(self):
        """Price patterns with ₹, Rs, or rupees must be classified as PRICE."""
        text = "Price of the item is ₹500 today"
        numbers = self.service.extract_and_classify_numbers(text, lang="en")
        self.assertTrue(any(n.category == "PRICE" and n.normalized == "500" for n in numbers))
        price_num = [n for n in numbers if n.category == "PRICE"][0]
        self.assertEqual(price_num.spoken_text, "500 rupees")

    def test_number_categorization_phone(self):
        """10-digit Indian mobile numbers must be classified as PHONE_NUMBER."""
        text = "Contact support at 9876543210 for emergency assistance"
        numbers = self.service.extract_and_classify_numbers(text, lang="en")
        self.assertTrue(any(n.category == "PHONE_NUMBER" and n.normalized == "9876543210" for n in numbers))

    def test_number_categorization_decimal(self):
        """Decimal values must be classified as DECIMAL."""
        text = "Weight measured: 12.50 kg"
        numbers = self.service.extract_and_classify_numbers(text, lang="en")
        self.assertTrue(any(n.category == "DECIMAL" and n.normalized == "12.50" for n in numbers))

    def test_number_categorization_hindi_speech(self):
        """Prices formatted for Hindi speech must include रुपये."""
        text = "मूल्य ₹250"
        numbers = self.service.extract_and_classify_numbers(text, lang="hi")
        price_num = [n for n in numbers if n.category == "PRICE"][0]
        self.assertIn("रुपये", price_num.spoken_text)

    def test_empty_frame_handling(self):
        """Blank image returns clean response without throwing exceptions."""
        blank_frame = np.full((200, 200, 3), (255, 255, 255), dtype=np.uint8)
        resp = self.service.read_text(blank_frame, mode="full_text", lang="en")
        self.assertFalse(resp.has_text)
        self.assertEqual(resp.text, "")
        self.assertIn("No readable text detected", resp.spoken_text)


class TestTextReaderEndpoints(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_post_text_read_invalid_content_type(self):
        """Uploading non-image returns HTTP 400."""
        files = {"file": ("notes.txt", b"plain text content", "text/plain")}
        r = self.client.post("/api/v1/text/read", files=files)
        self.assertEqual(r.status_code, 400)
        self.assertIn("Invalid file type", r.json()["detail"])

    def test_post_text_read_empty_file(self):
        """Uploading empty file returns HTTP 400."""
        files = {"file": ("empty.png", b"", "image/png")}
        r = self.client.post("/api/v1/text/read", files=files)
        self.assertEqual(r.status_code, 400)
        self.assertIn("Empty image file", r.json()["detail"])

    def test_post_text_read_valid_payload(self):
        """Uploading a valid JPEG returns HTTP 200 conforming to TextReaderResponse."""
        img_bytes = create_test_image(width=400, height=200, text="ROOM 101")
        files = {"file": ("sign.jpg", img_bytes, "image/jpeg")}
        r = self.client.post("/api/v1/text/read?mode=full_text&lang=en", files=files)
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertIn("text", data)
        self.assertIn("confidence", data)
        self.assertIn("spoken_text", data)
        self.assertIn("numbers", data)

    def test_post_text_read_numbers_endpoint(self):
        """POST /api/v1/text/read-numbers returns NumberReaderResponse."""
        img_bytes = create_test_image(width=400, height=200, text="Price Rs 250")
        files = {"file": ("price.jpg", img_bytes, "image/jpeg")}
        r = self.client.post("/api/v1/text/read-numbers?lang=en", files=files)
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertIn("numbers", data)
        self.assertIn("total_count", data)
        self.assertIn("spoken_text", data)


if __name__ == "__main__":
    unittest.main()
