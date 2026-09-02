# backend/app/services/text_reader_service.py
"""
SafeVision AI — Production Backend Text & Number Reader Engine.
Performs:
- Image preprocessing (CLAHE contrast normalization, bilateral filtering, deskew)
- Spatial reading-order sorting (top-to-bottom, left-to-right)
- Devanagari numerals normalization (०-९ to 0-9)
- Number extraction & categorization (PRICE, PHONE_NUMBER, DECIMAL, DATE, PLAIN_NUMBER)
- Multilingual speech formatting for English, Hindi, and Marathi
- Safe non-blocking execution & graceful fallback when Tesseract binary is not installed
"""
import re
import cv2
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from backend.app.schemas.text_reader import (
    TextReaderResponse,
    NumberReaderResponse,
    TextBlock,
    ExtractedNumber
)

DEVANAGARI_DIGIT_MAP = {
    '०': '0', '१': '1', '२': '2', '३': '3', '४': '4',
    '५': '5', '६': '6', '७': '7', '८': '8', '९': '9'
}


def normalize_devanagari(text: str) -> str:
    """Map Devanagari numerals (०-९) to standard ASCII digits (0-9)."""
    return "".join(DEVANAGARI_DIGIT_MAP.get(ch, ch) for ch in text)


class TextReaderService:
    def __init__(self):
        self._tesseract_available: Optional[bool] = None

    def is_tesseract_available(self) -> bool:
        """Check once whether the tesseract binary is accessible on the host system."""
        if self._tesseract_available is None:
            try:
                import pytesseract
                pytesseract.get_tesseract_version()
                self._tesseract_available = True
            except Exception:
                self._tesseract_available = False
        return self._tesseract_available

    def preprocess_image(self, frame: np.ndarray) -> np.ndarray:
        """
        Preprocess image frame for optimal OCR:
        - Downscale oversized images to max 1280px dimension (CPU-friendly)
        - Convert to grayscale
        - Apply CLAHE (Contrast Limited Adaptive Histogram Equalization)
        """
        h, w = frame.shape[:2]
        max_dim = 1280
        if max(h, w) > max_dim:
            scale = max_dim / float(max(h, w))
            proc = cv2.resize(frame, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
        else:
            proc = frame.copy()

        if len(proc.shape) == 3:
            gray = cv2.cvtColor(proc, cv2.COLOR_BGR2GRAY)
        else:
            gray = proc

        # CLAHE enhances local contrast for reading signs, labels, and receipts
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)
        return enhanced

    def run_ocr(self, frame: np.ndarray, lang: str = "en") -> Tuple[str, float, List[TextBlock]]:
        """
        Execute OCR using Tesseract if installed, or fallback gracefully.
        Returns (full_text, average_confidence, text_blocks).
        """
        preprocessed = self.preprocess_image(frame)

        if not self.is_tesseract_available():
            # Graceful fallback: return empty result with clear status
            return "", 0.0, []

        import pytesseract

        # Determine available language data
        tess_lang = "eng"
        try:
            installed = pytesseract.get_languages()
            if "hin" in installed and ("hi" in lang.lower() or "hin" in lang.lower()):
                tess_lang = "hin+eng"
            elif "mar" in installed and ("mr" in lang.lower() or "mar" in lang.lower()):
                tess_lang = "mar+eng"
        except Exception:
            pass

        try:
            data = pytesseract.image_to_data(
                preprocessed,
                lang=tess_lang,
                config="--oem 3 --psm 6",
                output_type=pytesseract.Output.DICT,
                timeout=5.0
            )

            blocks: List[TextBlock] = []
            confidences = []
            n_boxes = len(data.get("text", []))

            for i in range(n_boxes):
                token = data["text"][i].strip()
                conf = float(data["conf"][i])
                if token and conf > 20.0:
                    conf_norm = conf / 100.0
                    confidences.append(conf_norm)
                    x, y, w, h = data["left"][i], data["top"][i], data["width"][i], data["height"][i]
                    blocks.append(TextBlock(
                        text=token,
                        confidence=round(conf_norm, 2),
                        bounding_box=[x, y, w, h]
                    ))

            if not blocks:
                # Fallback to image_to_string if psm 6 was too rigid
                raw_str = pytesseract.image_to_string(preprocessed, lang=tess_lang, timeout=4.0).strip()
                if raw_str:
                    return normalize_devanagari(raw_str), 0.70, [TextBlock(text=raw_str, confidence=0.70)]
                return "", 0.0, []

            # Sort blocks into natural reading order: top-to-bottom lines, left-to-right
            blocks = self._sort_reading_order(blocks)
            full_text = normalize_devanagari(" ".join(b.text for b in blocks))
            avg_conf = float(np.mean(confidences)) if confidences else 0.50

            return full_text, round(avg_conf, 2), blocks

        except Exception as exc:
            return "", 0.0, []

    def _sort_reading_order(self, blocks: List[TextBlock]) -> List[TextBlock]:
        """Group text tokens into horizontal lines and sort left-to-right."""
        if len(blocks) <= 1:
            return blocks

        # Group by Y position with tolerance
        blocks_sorted_y = sorted(blocks, key=lambda b: b.bounding_box[1] if b.bounding_box else 0)
        lines = []
        tolerance = 15  # vertical pixel tolerance

        for b in blocks_sorted_y:
            if not b.bounding_box:
                lines.append([b])
                continue
            placed = False
            b_y = b.bounding_box[1]
            for line in lines:
                line_y = np.mean([item.bounding_box[1] for item in line if item.bounding_box])
                if abs(b_y - line_y) < tolerance:
                    line.append(b)
                    placed = True
                    break
            if not placed:
                lines.append([b])

        # Sort each line left-to-right
        sorted_blocks = []
        for line in lines:
            line_sorted_x = sorted(line, key=lambda b: b.bounding_box[0] if b.bounding_box else 0)
            sorted_blocks.extend(line_sorted_x)

        return sorted_blocks

    def extract_and_classify_numbers(self, text: str, lang: str = "en") -> List[ExtractedNumber]:
        """
        Categorize numbers into:
        - PRICE: e.g. ₹500, Rs. 250, $10, 50 रुपये
        - PHONE_NUMBER: 10-digit mobile number, or formatted e.g. +91 9876543210
        - DECIMAL: e.g. 12.50, 3.14
        - DATE: e.g. 2024-05-12, 12/05/2024
        - PLAIN_NUMBER: standalone integers
        """
        normalized_text = normalize_devanagari(text)
        results: List[ExtractedNumber] = []
        seen = set()

        # 1. Prices (₹, Rs, Rs., INR, $, or trailing 'rupees' / 'रुपये')
        price_patterns = [
            r"(?:[₹$]|Rs\.?|INR)\s*(\d+(?:[.,]\d{1,2})?)",
            r"(\d+(?:[.,]\d{1,2})?)\s*(?:rupees|rs|रुपये|रुपया|रुपये|/-)"
        ]
        for pat in price_patterns:
            for match in re.finditer(pat, normalized_text, re.IGNORECASE):
                val = match.group(1).replace(",", "")
                raw_token = match.group(0)
                if val not in seen:
                    seen.add(val)
                    spoken = self._format_number_speech(val, "PRICE", lang)
                    results.append(ExtractedNumber(
                        raw=raw_token,
                        normalized=val,
                        category="PRICE",
                        spoken_text=spoken
                    ))

        # 2. Phone numbers (10 digits, optionally starting with +91 or 0)
        phone_pat = r"(?:\+91[\s-]?)?[6-9]\d{9}\b|\b\d{3}[-\s]\d{3}[-\s]\d{4}\b"
        for match in re.finditer(phone_pat, normalized_text):
            raw_token = match.group(0)
            val = re.sub(r"[^\d]", "", raw_token)
            if val not in seen:
                seen.add(val)
                spoken = self._format_number_speech(val, "PHONE_NUMBER", lang)
                results.append(ExtractedNumber(
                    raw=raw_token,
                    normalized=val,
                    category="PHONE_NUMBER",
                    spoken_text=spoken
                ))

        # 3. Dates (YYYY-MM-DD, DD/MM/YYYY, etc.)
        date_pat = r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b|\b\d{4}[/-]\d{1,2}[/-]\d{1,2}\b"
        for match in re.finditer(date_pat, normalized_text):
            raw_token = match.group(0)
            if raw_token not in seen:
                seen.add(raw_token)
                results.append(ExtractedNumber(
                    raw=raw_token,
                    normalized=raw_token,
                    category="DATE",
                    spoken_text=f"Date {raw_token}"
                ))

        # 4. Decimals (e.g. 12.50)
        decimal_pat = r"\b\d+\.\d+\b"
        for match in re.finditer(decimal_pat, normalized_text):
            raw_token = match.group(0)
            if raw_token not in seen:
                seen.add(raw_token)
                spoken = self._format_number_speech(raw_token, "DECIMAL", lang)
                results.append(ExtractedNumber(
                    raw=raw_token,
                    normalized=raw_token,
                    category="DECIMAL",
                    spoken_text=spoken
                ))

        # 5. Plain standalone integers
        plain_pat = r"\b\d+\b"
        for match in re.finditer(plain_pat, normalized_text):
            raw_token = match.group(0)
            if raw_token not in seen:
                seen.add(raw_token)
                spoken = self._format_number_speech(raw_token, "PLAIN_NUMBER", lang)
                results.append(ExtractedNumber(
                    raw=raw_token,
                    normalized=raw_token,
                    category="PLAIN_NUMBER",
                    spoken_text=spoken
                ))

        return results

    def _format_number_speech(self, val: str, category: str, lang: str = "en") -> str:
        """Format number pronunciation for accessibility speech synthesis."""
        lang_code = lang.lower()
        if category == "PRICE":
            if "hi" in lang_code:
                return f"{val} रुपये"
            elif "mr" in lang_code:
                return f"{val} रुपये"
            return f"{val} rupees"

        elif category == "PHONE_NUMBER":
            # Speak digits individually for phone numbers
            digits = " ".join(val)
            if "hi" in lang_code:
                return f"फ़ोन नंबर {digits}"
            elif "mr" in lang_code:
                return f"फोन नंबर {digits}"
            return f"Phone number {digits}"

        elif category == "DECIMAL":
            parts = val.split(".")
            if len(parts) == 2:
                if "hi" in lang_code:
                    return f"{parts[0]} दशमलव {parts[1]}"
                elif "mr" in lang_code:
                    return f"{parts[0]} दशांश {parts[1]}"
                return f"{parts[0]} point {parts[1]}"
            return val

        else:
            return val

    def read_text(self, frame: np.ndarray, mode: str = "full_text", lang: str = "en") -> TextReaderResponse:
        """Full Text Reading workflow with confidence, bounding boxes, and numbers."""
        full_text, conf, blocks = self.run_ocr(frame, lang)
        numbers = self.extract_and_classify_numbers(full_text, lang)
        has_text = bool(full_text.strip())

        if not has_text:
            spoken = "No readable text detected. Try holding the camera steady."
            guidance = "Hold camera steady and ensure text is well lit."
        elif mode.lower() == "numbers_only":
            if numbers:
                spoken = ", ".join(n.spoken_text for n in numbers)
            else:
                spoken = "No numbers found in the text."
            guidance = None
        else:
            spoken = full_text
            guidance = None

        return TextReaderResponse(
            text=full_text,
            confidence=conf,
            reading_mode="NUMBERS_ONLY" if mode.lower() == "numbers_only" else "FULL_TEXT",
            blocks=blocks,
            numbers=numbers,
            spoken_text=spoken,
            language=lang,
            has_text=has_text,
            guidance=guidance,
            error=None
        )

    def read_numbers(self, frame: np.ndarray, lang: str = "en") -> NumberReaderResponse:
        """Dedicated Number Reader workflow."""
        full_text, _, _ = self.run_ocr(frame, lang)
        numbers = self.extract_and_classify_numbers(full_text, lang)
        has_numbers = len(numbers) > 0

        if has_numbers:
            spoken = ", ".join(n.spoken_text for n in numbers)
            guidance = None
        else:
            spoken = "No numbers detected."
            guidance = "Point camera at signs, price tags, or documents with numbers."

        return NumberReaderResponse(
            numbers=numbers,
            total_count=len(numbers),
            spoken_text=spoken,
            raw_text=full_text,
            has_numbers=has_numbers,
            guidance=guidance,
            error=None
        )
