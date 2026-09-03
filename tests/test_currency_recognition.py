# tests/test_currency_recognition.py
import io
import unittest
import numpy as np
import cv2
from PIL import Image
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services.currency_service import CurrencyService, CONFIDENCE_THRESHOLD


def create_test_image(width=400, height=200, color_bgr=(120, 120, 120), text=None):
    """Generate an in-memory JPEG test image with optional text and color."""
    img = np.full((height, width, 3), color_bgr, dtype=np.uint8)
    if text:
        cv2.putText(img, text, (30, height // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    buf = io.BytesIO()
    pil_img = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    pil_img.save(buf, format="JPEG")
    buf.seek(0)
    return buf.getvalue()


class TestCurrencyRecognitionService(unittest.TestCase):
    def setUp(self):
        self.service = CurrencyService()

    def test_unknown_image_never_guesses_denomination(self):
        """Random or blank image must return UNKNOWN with confidence below threshold."""
        blank_frame = np.full((300, 300, 3), (200, 200, 200), dtype=np.uint8)
        resp = self.service.recognize_currency(blank_frame, lang="en")
        self.assertFalse(resp.recognized)
        self.assertEqual(resp.denomination, "UNKNOWN")
        self.assertEqual(resp.value, 0)
        self.assertLess(resp.confidence, CONFIDENCE_THRESHOLD)
        self.assertIn("Unable to confidently identify currency", resp.spoken_text)

    def test_multilingual_announcements_for_unknown(self):
        """Spoken guidance for unknown currency must be properly localized."""
        blank_frame = np.full((300, 300, 3), (200, 200, 200), dtype=np.uint8)
        hi_resp = self.service.recognize_currency(blank_frame, lang="hi")
        self.assertIn("मुद्रा की पहचान विश्वासपूर्वक नहीं हो सकी", hi_resp.spoken_text)

        mr_resp = self.service.recognize_currency(blank_frame, lang="mr")
        self.assertIn("चलन खात्रीपूर्वक ओळखता आले नाही", mr_resp.spoken_text)

    def test_blurry_image_returns_guidance(self):
        """Severely blurred image must be flagged with guidance."""
        blurred = np.zeros((300, 300, 3), dtype=np.uint8)
        resp = self.service.recognize_currency(blurred, lang="en")
        self.assertFalse(resp.recognized)
        self.assertIsNotNone(resp.guidance)

    def test_valid_note_500_recognition(self):
        """Stone grey note with aspect ratio ~2.2 and '500' OCR token."""
        # Stone grey BGR ~ (130, 130, 130)
        h, w = 200, 440
        note_500 = np.full((h, w, 3), (130, 130, 130), dtype=np.uint8)
        cv2.putText(note_500, "500 RESERVE BANK OF INDIA", (20, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (20, 20, 20), 2)

        # Mock extract_ocr_tokens to simulate OCR reading "500", "RESERVE", "BANK"
        orig_extract = self.service.extract_ocr_tokens
        self.service.extract_ocr_tokens = lambda frame: (["500", "RESERVE", "BANK", "INDIA"], "500 RESERVE BANK OF INDIA")
        try:
            resp = self.service.recognize_currency(note_500, lang="en")
            self.assertTrue(resp.recognized)
            self.assertEqual(resp.denomination, "₹500 NOTE")
            self.assertEqual(resp.value, 500)
            self.assertGreaterEqual(resp.confidence, CONFIDENCE_THRESHOLD)
            self.assertIn("Five Hundred Rupees Note", resp.spoken_text)
        finally:
            self.service.extract_ocr_tokens = orig_extract

    def test_valid_coin_5_recognition(self):
        """Circular coin with '5' token."""
        h, w = 300, 300
        coin_frame = np.full((h, w, 3), (50, 50, 50), dtype=np.uint8)
        # Golden BGR (50, 180, 200)
        cv2.circle(coin_frame, (150, 150), 100, (50, 180, 200), -1)

        orig_extract = self.service.extract_ocr_tokens
        self.service.extract_ocr_tokens = lambda frame: (["5", "RUPEES"], "5 RUPEES")
        try:
            resp = self.service.recognize_currency(coin_frame, lang="hi")
            self.assertTrue(resp.recognized)
            self.assertEqual(resp.denomination, "₹5 COIN")
            self.assertEqual(resp.value, 5)
            self.assertEqual(resp.currency_type, "COIN")
            self.assertIn("पाँच रुपये का सिक्का", resp.spoken_text)
        finally:
            self.service.extract_ocr_tokens = orig_extract

    def test_note_never_identified_by_number_alone(self):
        """CRITICAL: A note must NEVER be identified using denomination number alone."""
        # Square white receipt or paper with '100' written on it
        h, w = 300, 300
        paper_frame = np.full((h, w, 3), (240, 240, 240), dtype=np.uint8)
        cv2.putText(paper_frame, "100", (50, 150), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (10, 10, 10), 2)

        orig_extract = self.service.extract_ocr_tokens
        # Only '100' detected, no RBI keywords, white/neutral color (no lavender)
        self.service.extract_ocr_tokens = lambda frame: (["100"], "100")
        try:
            resp = self.service.recognize_currency(paper_frame, lang="en")
            # Must NOT be recognized as ₹100 note!
            self.assertFalse(resp.recognized)
            self.assertEqual(resp.denomination, "UNKNOWN")
            self.assertLess(resp.confidence, CONFIDENCE_THRESHOLD)
        finally:
            self.service.extract_ocr_tokens = orig_extract

    def test_contradictory_signals_penalized_and_rejected(self):
        """If OCR says 100 but color is Bright Orange of ₹200, it must be rejected."""
        h, w = 200, 430
        # Bright Orange BGR ~ (20, 140, 240) in HSV is H~18, S~230, V~240
        orange_frame = np.zeros((h, w, 3), dtype=np.uint8)
        orange_hsv = np.full((h, w, 3), (18, 230, 240), dtype=np.uint8)
        orange_bgr = cv2.cvtColor(orange_hsv, cv2.COLOR_HSV2BGR)

        orig_extract = self.service.extract_ocr_tokens
        # Contradictory: OCR says '100'
        self.service.extract_ocr_tokens = lambda frame: (["100"], "100")
        try:
            resp = self.service.recognize_currency(orange_bgr, lang="en")
            self.assertFalse(resp.recognized)
            self.assertNotEqual(resp.denomination, "₹100 NOTE")
            self.assertLess(resp.confidence, CONFIDENCE_THRESHOLD)
        finally:
            self.service.extract_ocr_tokens = orig_extract

    def test_valid_note_10_recognition(self):
        """Chocolate brown note with ~2.15 aspect ratio and '10' token."""
        h, w = 200, 430
        # Chocolate Brown HSV: H~14, S~100, V~100
        brown_hsv = np.full((h, w, 3), (14, 100, 100), dtype=np.uint8)
        brown_bgr = cv2.cvtColor(brown_hsv, cv2.COLOR_HSV2BGR)
        cv2.putText(brown_bgr, "10 RESERVE BANK OF INDIA", (20, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (10, 10, 10), 2)

        orig_extract = self.service.extract_ocr_tokens
        self.service.extract_ocr_tokens = lambda frame: (["10", "RESERVE", "BANK"], "10 RESERVE BANK OF INDIA")
        try:
            resp = self.service.recognize_currency(brown_bgr, lang="en")
            self.assertTrue(resp.recognized)
            self.assertEqual(resp.denomination, "₹10 NOTE")
            self.assertEqual(resp.value, 10)
        finally:
            self.service.extract_ocr_tokens = orig_extract

    def test_valid_note_50_recognition(self):
        """Fluorescent blue note with ~2.05 aspect ratio and '50' token."""
        h, w = 200, 410
        # Fluorescent Blue HSV: H~100, S~140, V~160
        blue_hsv = np.full((h, w, 3), (100, 140, 160), dtype=np.uint8)
        blue_bgr = cv2.cvtColor(blue_hsv, cv2.COLOR_HSV2BGR)
        cv2.putText(blue_bgr, "50 RESERVE BANK OF INDIA", (20, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (10, 10, 10), 2)

        orig_extract = self.service.extract_ocr_tokens
        self.service.extract_ocr_tokens = lambda frame: (["50", "RESERVE", "BANK"], "50 RESERVE BANK OF INDIA")
        try:
            resp = self.service.recognize_currency(blue_bgr, lang="en")
            self.assertTrue(resp.recognized)
            self.assertEqual(resp.denomination, "₹50 NOTE")
            self.assertEqual(resp.value, 50)
        finally:
            self.service.extract_ocr_tokens = orig_extract

    def test_valid_note_200_recognition(self):
        """Bright orange note with ~2.15 aspect ratio and '200' token."""
        h, w = 200, 430
        # Bright orange HSV: H~18, S~190, V~200
        orange_hsv = np.full((h, w, 3), (18, 190, 200), dtype=np.uint8)
        orange_bgr = cv2.cvtColor(orange_hsv, cv2.COLOR_HSV2BGR)
        cv2.putText(orange_bgr, "200 RESERVE BANK OF INDIA", (20, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (10, 10, 10), 2)

        orig_extract = self.service.extract_ocr_tokens
        self.service.extract_ocr_tokens = lambda frame: (["200", "RESERVE", "BANK"], "200 RESERVE BANK OF INDIA")
        try:
            resp = self.service.recognize_currency(orange_bgr, lang="en")
            self.assertTrue(resp.recognized)
            self.assertEqual(resp.denomination, "₹200 NOTE")
            self.assertEqual(resp.value, 200)
        finally:
            self.service.extract_ocr_tokens = orig_extract

    def test_valid_coin_10_recognition(self):
        """Circular coin with '10' token and bimetallic profile."""
        h, w = 300, 300
        coin_frame = np.full((h, w, 3), (40, 40, 40), dtype=np.uint8)
        # Silver outer ring
        cv2.circle(coin_frame, (150, 150), 100, (180, 180, 180), -1)
        # Bronze core
        cv2.circle(coin_frame, (150, 150), 55, (50, 120, 170), -1)

        orig_extract = self.service.extract_ocr_tokens
        self.service.extract_ocr_tokens = lambda frame: (["10", "RUPEES"], "10 RUPEES")
        try:
            resp = self.service.recognize_currency(coin_frame, lang="en")
            self.assertTrue(resp.recognized)
            self.assertEqual(resp.denomination, "₹10 COIN")
            self.assertEqual(resp.value, 10)
            self.assertEqual(resp.currency_type, "COIN")
        finally:
            self.service.extract_ocr_tokens = orig_extract

    def test_valid_coin_20_recognition(self):
        """Coin with '20' token."""
        h, w = 300, 300
        coin_frame = np.full((h, w, 3), (40, 40, 40), dtype=np.uint8)
        cv2.circle(coin_frame, (150, 150), 100, (170, 170, 170), -1)
        cv2.circle(coin_frame, (150, 150), 55, (60, 140, 190), -1)

        orig_extract = self.service.extract_ocr_tokens
        self.service.extract_ocr_tokens = lambda frame: (["20", "RUPEES"], "20 RUPEES")
        try:
            resp = self.service.recognize_currency(coin_frame, lang="mr")
            self.assertTrue(resp.recognized)
            self.assertEqual(resp.denomination, "₹20 COIN")
            self.assertEqual(resp.value, 20)
            self.assertEqual(resp.currency_type, "COIN")
            self.assertIn("वीस रुपयांचे नाणे", resp.spoken_text)
        finally:
            self.service.extract_ocr_tokens = orig_extract


class TestCurrencyEndpoints(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_post_currency_recognize_invalid_content_type(self):
        """Uploading non-image must return HTTP 400."""
        files = {"file": ("test.txt", b"plain text", "text/plain")}
        r = self.client.post("/api/v1/currency/recognize", files=files)
        self.assertEqual(r.status_code, 400)
        self.assertIn("Invalid file type", r.json()["detail"])

    def test_post_currency_recognize_empty_file(self):
        """Uploading empty file must return HTTP 400."""
        files = {"file": ("empty.jpg", b"", "image/jpeg")}
        r = self.client.post("/api/v1/currency/recognize", files=files)
        self.assertEqual(r.status_code, 400)
        self.assertIn("Empty image file", r.json()["detail"])

    def test_post_currency_recognize_corrupted_image(self):
        """Uploading corrupt image bytes must return HTTP 400."""
        files = {"file": ("corrupt.jpg", b"NOT_A_VALID_IMAGE_BYTES", "image/jpeg")}
        r = self.client.post("/api/v1/currency/recognize", files=files)
        self.assertEqual(r.status_code, 400)
        self.assertIn("Could not decode image", r.json()["detail"])

    def test_post_currency_recognize_valid_payload(self):
        """Uploading a valid JPEG returns 200 and adheres to CurrencyRecognitionResponse schema."""
        img_bytes = create_test_image(width=400, height=200, color_bgr=(128, 128, 128))
        files = {"file": ("currency.jpg", img_bytes, "image/jpeg")}
        r = self.client.post("/api/v1/currency/recognize?lang=en", files=files)
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertIn("denomination", data)
        self.assertIn("confidence", data)
        self.assertIn("spoken_text", data)
        self.assertIn("recognized", data)


if __name__ == "__main__":
    unittest.main()
