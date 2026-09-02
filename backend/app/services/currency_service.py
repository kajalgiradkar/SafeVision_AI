# backend/app/services/currency_service.py
"""
SafeVision AI — Production Backend Currency Recognition Engine.
Evaluates multi-modal visual evidence:
- Chromatic distribution in HSV color space
- Aspect ratio and geometric contour analysis
- RBI keyword & numeral token matching
- Frame luminance and blur quality assessment
Strictly adheres to safe thresholding: NEVER guesses a denomination.
Supports Indian Rupee (INR) notes (₹10, ₹20, ₹50, ₹100, ₹200, ₹500) and coins (₹1, ₹2, ₹5, ₹10, ₹20).
Multilingual output in English, Hindi, and Marathi.
"""
import re
import cv2
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
from backend.app.schemas.currency import CurrencyRecognitionResponse

# Canonical Indian Rupee Denomination Definitions
DENOMINATIONS = {
    # ── Banknotes (RBI Mahatma Gandhi New Series) ──
    "INR_10_NOTE": {
        "value": 10,
        "type": "NOTE",
        "displayName": "Ten Rupees Note",
        "shortLabel": "₹10 NOTE",
        "hindiName": "दस रुपये का नोट",
        "marathiName": "दहा रुपयांची नोट",
        "colorDescription": "Chocolate Brown",
        # HSV in OpenCV scale: H: 0-179, S: 0-255, V: 0-255
        "hMin": 8, "hMax": 22, "sMin": 60, "vMin": 50, "vMax": 170,
        "aspectRatio": 2.15,
        "tokens": ["10", "TEN", "दस", "दहा", "१०"]
    },
    "INR_20_NOTE": {
        "value": 20,
        "type": "NOTE",
        "displayName": "Twenty Rupees Note",
        "shortLabel": "₹20 NOTE",
        "hindiName": "बीस रुपये का नोट",
        "marathiName": "वीस रुपयांची नोट",
        "colorDescription": "Greenish Yellow",
        "hMin": 24, "hMax": 42, "sMin": 70, "vMin": 80, "vMax": 220,
        "aspectRatio": 2.15,
        "tokens": ["20", "TWENTY", "बीस", "वीस", "२०"]
    },
    "INR_50_NOTE": {
        "value": 50,
        "type": "NOTE",
        "displayName": "Fifty Rupees Note",
        "shortLabel": "₹50 NOTE",
        "hindiName": "पचास रुपये का नोट",
        "marathiName": "पन्नास रुपयांची नोट",
        "colorDescription": "Fluorescent Blue",
        "hMin": 85, "hMax": 115, "sMin": 70, "vMin": 90, "vMax": 240,
        "aspectRatio": 2.05,
        "tokens": ["50", "FIFTY", "पचास", "पन्नास", "५०"]
    },
    "INR_100_NOTE": {
        "value": 100,
        "type": "NOTE",
        "displayName": "One Hundred Rupees Note",
        "shortLabel": "₹100 NOTE",
        "hindiName": "एक सौ रुपये का नोट",
        "marathiName": "शंभर रुपयांची नोट",
        "colorDescription": "Lavender",
        "hMin": 120, "hMax": 150, "sMin": 30, "sMax": 170, "vMin": 70, "vMax": 220,
        "aspectRatio": 2.10,
        "tokens": ["100", "HUNDRED", "एक सौ", "शंभर", "१००"]
    },
    "INR_200_NOTE": {
        "value": 200,
        "type": "NOTE",
        "displayName": "Two Hundred Rupees Note",
        "shortLabel": "₹200 NOTE",
        "hindiName": "दो सौ रुपये का नोट",
        "marathiName": "दोनशे रुपयांची नोट",
        "colorDescription": "Bright Orange-Yellow",
        "hMin": 12, "hMax": 26, "sMin": 140, "vMin": 150, "vMax": 255,
        "aspectRatio": 2.15,
        "tokens": ["200", "TWO HUNDRED", "दो सौ", "दोनशे", "२००"]
    },
    "INR_500_NOTE": {
        "value": 500,
        "type": "NOTE",
        "displayName": "Five Hundred Rupees Note",
        "shortLabel": "₹500 NOTE",
        "hindiName": "पाँच सौ रुपये का नोट",
        "marathiName": "पाचशे रुपयांची नोट",
        "colorDescription": "Stone Grey",
        # Grey has low saturation (< 55) and moderate brightness
        "hMin": 0, "hMax": 179, "sMax": 55, "vMin": 60, "vMax": 205,
        "aspectRatio": 2.25,
        "tokens": ["500", "FIVE HUNDRED", "पाँच सौ", "पाचशे", "५००"]
    },
    # ── Coins ──
    "INR_1_COIN": {
        "value": 1,
        "type": "COIN",
        "displayName": "One Rupee Coin",
        "shortLabel": "₹1 COIN",
        "hindiName": "एक रुपये का सिक्का",
        "marathiName": "एक रुपयाचे नाणे",
        "colorDescription": "Stainless Steel / Silver",
        "aspectRatio": 1.0,
        "tokens": ["1", "ONE", "एक", "१"]
    },
    "INR_2_COIN": {
        "value": 2,
        "type": "COIN",
        "displayName": "Two Rupees Coin",
        "shortLabel": "₹2 COIN",
        "hindiName": "दो रुपये का सिक्का",
        "marathiName": "दोन रुपयांचे नाणे",
        "colorDescription": "Stainless Steel / Nickel",
        "aspectRatio": 1.0,
        "tokens": ["2", "TWO", "दो", "दोन", "२"]
    },
    "INR_5_COIN": {
        "value": 5,
        "type": "COIN",
        "displayName": "Five Rupees Coin",
        "shortLabel": "₹5 COIN",
        "hindiName": "पाँच रुपये का सिक्का",
        "marathiName": "पाच रुपयांचे नाणे",
        "colorDescription": "Nickel-Brass / Golden",
        "hMin": 18, "hMax": 36, "sMin": 60, "vMin": 80, "vMax": 230,
        "aspectRatio": 1.0,
        "tokens": ["5", "FIVE", "पाँच", "पाच", "५"]
    },
    "INR_10_COIN": {
        "value": 10,
        "type": "COIN",
        "displayName": "Ten Rupees Coin",
        "shortLabel": "₹10 COIN",
        "hindiName": "दस रुपये का सिक्का",
        "marathiName": "दहा रुपयांचे नाणे",
        "colorDescription": "Bi-Metallic (Bronze-Aluminium Core, Cupro-Nickel Ring)",
        "aspectRatio": 1.0,
        "tokens": ["10", "TEN", "दस", "दहा", "१०"]
    },
    "INR_20_COIN": {
        "value": 20,
        "type": "COIN",
        "displayName": "Twenty Rupees Coin",
        "shortLabel": "₹20 COIN",
        "hindiName": "बीस रुपये का सिक्का",
        "marathiName": "वीस रुपयांचे नाणे",
        "colorDescription": "Bi-Metallic 12-Sided (Nickel-Brass Core)",
        "aspectRatio": 1.0,
        "tokens": ["20", "TWENTY", "बीस", "वीस", "२०"]
    },
}

RBI_KEYWORDS = [
    "RESERVE", "BANK", "INDIA", "BHARATIYA", "RUPEES", "RUPEE",
    "PROMISE", "GOVERNOR", "CENTRAL", "GUARANTEED", "MAHATMA", "GANDHI",
    "भारतीय", "रिजर्व", "बैंक", "रुपये", "रुपया", "भारत", "सत्यमेव", "जयते"
]

CONFIDENCE_THRESHOLD = 0.60


class CurrencyService:
    def __init__(self):
        # Lazy OCR reference
        self._ocr_initialized = False

    def assess_frame_quality(self, frame: np.ndarray) -> Dict[str, Any]:
        """Assess lighting and blur to provide actionable camera feedback."""
        if frame is None or frame.size == 0:
            return {"usable": False, "guidance": "Camera image unavailable."}

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if len(frame.shape) == 3 else frame
        avg_lum = float(np.mean(gray))
        blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())

        if avg_lum < 25.0:
            return {"usable": False, "guidance": "Image is too dark. Increase lighting."}
        if avg_lum > 245.0:
            return {"usable": False, "guidance": "Image is washed out or overexposed."}
        if blur_score < 12.0:
            return {"usable": False, "guidance": "Image is blurry. Hold camera steady."}

        return {"usable": True, "guidance": None, "lum": avg_lum, "blur": blur_score}

    def extract_chromatic_features(self, frame: np.ndarray) -> Dict[str, float]:
        """Compute dominant HSV color components from the central ROI."""
        h, w = frame.shape[:2]
        # Focus on the central 70% of the image to reduce background clutter
        y1, y2 = int(h * 0.15), int(h * 0.85)
        x1, x2 = int(w * 0.15), int(w * 0.85)
        crop = frame[y1:y2, x1:x2]

        hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
        h_channel, s_channel, v_channel = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]

        return {
            "hue": float(np.median(h_channel)),
            "sat": float(np.median(s_channel)),
            "val": float(np.median(v_channel))
        }

    def estimate_geometry(self, frame: np.ndarray) -> Tuple[float, bool]:
        """Estimate aspect ratio and whether the prominent shape is circular (coin)."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if len(frame.shape) == 3 else frame
        blurred = cv2.GaussianBlur(gray, (7, 7), 0)
        _, thresh = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            h, w = frame.shape[:2]
            aspect = max(w, h) / float(max(1, min(w, h)))
            return aspect, False

        # Find the largest contour by area
        c = max(contours, key=cv2.contourArea)
        x, y, w, h = cv2.boundingRect(c)
        aspect = max(w, h) / float(max(1, min(w, h)))

        # Circularity check: 4 * pi * Area / Perimeter^2
        perimeter = cv2.arcLength(c, True)
        area = cv2.contourArea(c)
        circularity = (4 * np.pi * area) / (perimeter * perimeter) if perimeter > 0 else 0.0
        is_circular = circularity > 0.70 and 0.85 <= aspect <= 1.25

        return float(aspect), bool(is_circular)

    def extract_ocr_tokens(self, frame: np.ndarray) -> Tuple[List[str], str]:
        """Extract keywords and numerals using available OCR engine or fallback."""
        tokens = []
        raw_text = ""
        try:
            import pytesseract
            # Run lightweight Tesseract if binary is available
            raw_text = pytesseract.image_to_string(frame, timeout=2.0)
            clean_text = raw_text.upper()
            # Find numbers
            digits = re.findall(r"\b(10|20|50|100|200|500|1|2|5)\b", clean_text)
            tokens.extend(digits)
            # Find RBI keywords
            for kw in RBI_KEYWORDS:
                if kw in clean_text:
                    tokens.append(kw)
        except Exception:
            # Tesseract binary not configured or timed out; OCR tokens skipped gracefully
            pass

        return tokens, raw_text

    def recognize_currency(self, frame: np.ndarray, lang: str = "en") -> CurrencyRecognitionResponse:
        """
        Main entry point for currency recognition on a camera frame.
        Guarantees non-guessing behavior: if signals are weak, returns UNKNOWN.
        """
        # 1. Resize high-resolution frames for fast, CPU-friendly evaluation
        h, w = frame.shape[:2]
        max_dim = 800
        if max(h, w) > max_dim:
            scale = max_dim / float(max(h, w))
            proc_frame = cv2.resize(frame, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
        else:
            proc_frame = frame

        # 2. Quality assessment
        quality = self.assess_frame_quality(proc_frame)
        if not quality["usable"]:
            return self._build_unknown_response(
                confidence=0.15,
                guidance=quality.get("guidance", "Poor frame quality"),
                lang=lang
            )

        # 3. Extract multi-modal signals
        chroma = self.extract_chromatic_features(proc_frame)
        aspect, is_circular = self.estimate_geometry(proc_frame)
        ocr_tokens, raw_ocr = self.extract_ocr_tokens(proc_frame)

        # 4. Score all supported denominations
        scored_candidates = []
        for denom_id, spec in DENOMINATIONS.items():
            score = 0.0
            type_is_coin = spec["type"] == "COIN"

            # 4a. Geometry & Aspect Ratio Match
            if type_is_coin:
                if is_circular or 0.85 <= aspect <= 1.25:
                    score += 0.35
                else:
                    score -= 0.20
            else:
                # Banknotes have aspect ratio ~2.0-2.3
                if 1.70 <= aspect <= 2.60:
                    score += 0.25
                elif aspect < 1.4:
                    score -= 0.15

            # 4b. Chromatic Profile Match
            color_match = False
            if "hMin" in spec and "hMax" in spec:
                h_val = chroma["hue"]
                s_val = chroma["sat"]
                v_val = chroma["val"]

                h_match = spec["hMin"] <= h_val <= spec["hMax"]
                s_match = s_val >= spec.get("sMin", 0) and s_val <= spec.get("sMax", 255)
                v_match = v_val >= spec.get("vMin", 0) and v_val <= spec.get("vMax", 255)

                if h_match and s_match and v_match:
                    color_match = True
                    score += 0.40
            elif denom_id == "INR_500_NOTE":
                # Stone Grey: low saturation, moderate brightness
                if chroma["sat"] < 55 and 60 <= chroma["val"] <= 205:
                    color_match = True
                    score += 0.40

            # 4c. OCR Token Match (High Precision)
            token_matches = [t for t in spec["tokens"] if t in ocr_tokens or t in raw_ocr]
            if token_matches:
                score += 0.45

            # RBI security keywords present
            has_rbi = any(kw in ocr_tokens for kw in ["RESERVE", "BANK", "INDIA", "RUPEES", "भारतीय", "रिजर्व"])
            if has_rbi and not type_is_coin:
                score += 0.15

            confidence = max(0.0, min(1.0, score))
            scored_candidates.append((denom_id, spec, confidence, color_match))

        # 5. Select best candidate
        scored_candidates.sort(key=lambda x: x[2], reverse=True)
        best_id, best_spec, best_conf, best_color = scored_candidates[0]

        # 6. Apply Strict Accuracy Threshold: NEVER GUESS
        if best_conf < CONFIDENCE_THRESHOLD:
            # Report truthful uncertainty
            return self._build_unknown_response(
                confidence=float(best_conf),
                guidance="Unable to identify currency. Adjust angle or light.",
                lang=lang,
                ocr_tokens=ocr_tokens
            )

        # 7. Formulate localized spoken announcement
        lang_code = lang.lower()
        if "hi" in lang_code:
            spoken = f"भारतीय मुद्रा। {best_spec['hindiName']}।"
        elif "mr" in lang_code:
            spoken = f"भारतीय चलन. {best_spec['marathiName']}."
        else:
            spoken = f"Indian currency. {best_spec['displayName']}."

        conf_level = "HIGH" if best_conf >= 0.80 else "MEDIUM"

        return CurrencyRecognitionResponse(
            denomination=best_spec["shortLabel"],
            value=best_spec["value"],
            currency_type=best_spec["type"],
            currency_code="INR",
            confidence=round(best_conf, 2),
            confidence_level=conf_level,
            recognized=True,
            spoken_text=spoken,
            guidance=None,
            color_detected=best_spec.get("colorDescription"),
            ocr_tokens=ocr_tokens,
            error=None
        )

    def _build_unknown_response(
        self,
        confidence: float,
        guidance: str,
        lang: str = "en",
        ocr_tokens: Optional[List[str]] = None
    ) -> CurrencyRecognitionResponse:
        lang_code = lang.lower()
        if "hi" in lang_code:
            spoken = "मुद्रा की पहचान विश्वासपूर्वक नहीं हो सकी।"
        elif "mr" in lang_code:
            spoken = "चलन खात्रीपूर्वक ओळखता आले नाही."
        else:
            spoken = "Unable to confidently identify currency."

        return CurrencyRecognitionResponse(
            denomination="UNKNOWN",
            value=0,
            currency_type="UNKNOWN",
            currency_code="INR",
            confidence=round(max(0.10, min(0.55, confidence)), 2),
            confidence_level="UNCERTAIN",
            recognized=False,
            spoken_text=spoken,
            guidance=guidance,
            color_detected=None,
            ocr_tokens=ocr_tokens or [],
            error=None
        )
