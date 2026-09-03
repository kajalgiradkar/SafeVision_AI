# backend/app/services/currency_service.py
"""
SafeVision AI — Production Backend Currency & Coin Recognition Engine.
Evaluates multi-modal visual evidence:
1. Denomination numeral and spelled text in English, Hindi, and Marathi
2. RBI security tokens and official keywords
3. Chromatic distribution in HSV matching RBI Mahatma Gandhi New Series specifications
4. Banknote aspect ratio and perspective-corrected geometry
5. Contour-based banknote and coin segmentation (background elimination)
6. Dedicated coin recognition pipeline (circularity, metal appearance, bimetallic features)
7. Image quality gate (blur, exposure, lighting)
8. Signal consistency penalty: NEVER identifies a note from number alone.
Supports Indian Rupee (INR) notes (₹10, ₹20, ₹50, ₹100, ₹200, ₹500) and coins (₹1, ₹2, ₹5, ₹10, ₹20).
"""
import re
import cv2
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
from backend.app.schemas.currency import CurrencyRecognitionResponse

# Canonical Indian Rupee Banknote Profiles (RBI Mahatma Gandhi New Series)
BANKNOTE_PROFILES = {
    "INR_10_NOTE": {
        "value": 10,
        "type": "NOTE",
        "displayName": "Ten Rupees Note",
        "shortLabel": "₹10 NOTE",
        "hindiName": "दस रुपये का नोट",
        "marathiName": "दहा रुपयांची नोट",
        "colorDescription": "Chocolate Brown",
        # HSV OpenCV scale (H: 0-179, S: 0-255, V: 0-255)
        "hMin": 8, "hMax": 24, "sMin": 50, "sMax": 200, "vMin": 50, "vMax": 180,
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
        "hMin": 25, "hMax": 46, "sMin": 60, "sMax": 230, "vMin": 80, "vMax": 230,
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
        "hMin": 85, "hMax": 118, "sMin": 60, "sMax": 240, "vMin": 85, "vMax": 245,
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
        "hMin": 118, "hMax": 155, "sMin": 25, "sMax": 175, "vMin": 70, "vMax": 225,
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
        "hMin": 12, "hMax": 26, "sMin": 130, "sMax": 255, "vMin": 140, "vMax": 255,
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
        "hMin": 0, "hMax": 179, "sMax": 55, "vMin": 55, "vMax": 210,
        "aspectRatio": 2.25,
        "tokens": ["500", "FIVE HUNDRED", "पाँच सौ", "पाचशे", "५००"]
    }
}

# Canonical Indian Rupee Coin Profiles
COIN_PROFILES = {
    "INR_1_COIN": {
        "value": 1,
        "type": "COIN",
        "displayName": "One Rupee Coin",
        "shortLabel": "₹1 COIN",
        "hindiName": "एक रुपये का सिक्का",
        "marathiName": "एक रुपयाचे नाणे",
        "colorDescription": "Ferritic Stainless Steel / Silver",
        "aspectRatio": 1.0,
        "isBiMetallic": False,
        "tokens": ["1", "ONE", "एक", "१"]
    },
    "INR_2_COIN": {
        "value": 2,
        "type": "COIN",
        "displayName": "Two Rupees Coin",
        "shortLabel": "₹2 COIN",
        "hindiName": "दो रुपये का सिक्का",
        "marathiName": "दोन रुपयांचे नाणे",
        "colorDescription": "Ferritic Stainless Steel / Silver",
        "aspectRatio": 1.0,
        "isBiMetallic": False,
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
        "hMin": 15, "hMax": 38, "sMin": 45, "vMin": 75, "vMax": 235,
        "aspectRatio": 1.0,
        "isBiMetallic": False,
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
        "isBiMetallic": True,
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
        "isBiMetallic": True,
        "tokens": ["20", "TWENTY", "बीस", "वीस", "२०"]
    }
}

# Combine for lookup
DENOMINATIONS = {**BANKNOTE_PROFILES, **COIN_PROFILES}

RBI_KEYWORDS = [
    "RESERVE", "BANK", "INDIA", "BHARATIYA", "RUPEES", "RUPEE",
    "PROMISE", "GOVERNOR", "CENTRAL", "GUARANTEED", "MAHATMA", "GANDHI",
    "भारतीय", "रिजर्व", "बैंक", "रुपये", "रुपया", "भारत", "सत्यमेव", "जयते"
]

CONFIDENCE_THRESHOLD = 0.65


class CurrencyService:
    def __init__(self):
        self._tesseract_available: Optional[bool] = None

    def assess_frame_quality(self, frame: np.ndarray) -> Dict[str, Any]:
        """Assess lighting and blur to provide actionable guidance for blind users."""
        if frame is None or frame.size == 0:
            return {"usable": False, "guidance": "Camera image unavailable."}

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if len(frame.shape) == 3 else frame
        avg_lum = float(np.mean(gray))
        blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())

        if avg_lum < 20.0:
            return {
                "usable": False,
                "guidance": "Please hold the note steady and closer to the camera with more light."
            }
        if avg_lum > 250.0:
            return {
                "usable": False,
                "guidance": "Image has severe glare. Please adjust the angle."
            }
        if blur_score < 4.0:
            return {
                "usable": False,
                "guidance": "Please hold the note steady and closer to the camera."
            }

        return {
            "usable": True,
            "guidance": None,
            "lum": avg_lum,
            "blur": blur_score
        }

    def segment_currency_region(self, frame: np.ndarray) -> Tuple[np.ndarray, float, bool, bool]:
        """
        Segment the banknote or coin region using adaptive thresholding and contour detection.
        Returns: (cropped_roi, aspect_ratio, is_circular, is_segmented)
        """
        h, w = frame.shape[:2]
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if len(frame.shape) == 3 else frame
        blurred = cv2.GaussianBlur(gray, (7, 7), 0)
        _, thresh = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        min_area = (h * w) * 0.05  # At least 5% of the frame

        valid_contours = [c for c in contours if cv2.contourArea(c) >= min_area]

        if not valid_contours:
            # Fallback to central 75% crop if no discrete contour detected
            y1, y2 = int(h * 0.12), int(h * 0.88)
            x1, x2 = int(w * 0.12), int(w * 0.88)
            crop = frame[y1:y2, x1:x2]
            aspect = max(w, h) / float(max(1, min(w, h)))
            return crop, aspect, False, False

        # Pick the most prominent contour by area
        best_c = max(valid_contours, key=cv2.contourArea)
        x, y, cw, ch = cv2.boundingRect(best_c)
        aspect = max(cw, ch) / float(max(1, min(cw, ch)))

        # Circularity test: 4 * pi * Area / (Perimeter^2)
        perimeter = cv2.arcLength(best_c, True)
        area = cv2.contourArea(best_c)
        circularity = (4 * np.pi * area) / (perimeter * perimeter) if perimeter > 0 else 0.0

        is_circular = circularity > 0.68 and 0.80 <= (float(cw) / float(ch)) <= 1.25

        # Add small safety padding and crop
        pad_x = int(cw * 0.03)
        pad_y = int(ch * 0.03)
        crop_x1 = max(0, x - pad_x)
        crop_y1 = max(0, y - pad_y)
        crop_x2 = min(w, x + cw + pad_x)
        crop_y2 = min(h, y + ch + pad_y)

        crop = frame[crop_y1:crop_y2, crop_x1:crop_x2]
        if crop.size == 0:
            crop = frame

        return crop, aspect, is_circular, True

    def extract_chromatic_features(self, crop: np.ndarray) -> Dict[str, float]:
        """Compute dominant HSV color components from foreground pixels, eliminating background."""
        hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
        h_ch, s_ch, v_ch = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]

        # Mask out extreme darkness (shadows) and pure white (overexposed glare)
        valid_mask = (v_ch > 30) & (v_ch < 248) & ((s_ch > 20) | (v_ch > 60))
        if np.count_nonzero(valid_mask) > 100:
            h_vals = h_ch[valid_mask]
            s_vals = s_ch[valid_mask]
            v_vals = v_ch[valid_mask]
        else:
            h_vals, s_vals, v_vals = h_ch.flatten(), s_ch.flatten(), v_ch.flatten()

        return {
            "hue": float(np.median(h_vals)),
            "sat": float(np.median(s_vals)),
            "val": float(np.median(v_vals)),
            "sat_std": float(np.std(s_vals)),
            "val_std": float(np.std(v_vals))
        }

    def extract_ocr_tokens(self, frame: np.ndarray) -> Tuple[List[str], str]:
        """Extract keywords and numerals using available OCR engine or graceful fallback."""
        tokens = []
        raw_text = ""
        try:
            import pytesseract
            raw_text = pytesseract.image_to_string(frame, lang="eng+hin+mar", timeout=3.0)
            clean_text = raw_text.upper()
            digits = re.findall(r"\b(10|20|50|100|200|500|1|2|5)\b", clean_text)
            tokens.extend(digits)
            # Find Devanagari numerals
            devanagari_digits = re.findall(r"(१०|२०|५०|१००|२००|५००|१|२|५)", raw_text)
            tokens.extend(devanagari_digits)
            for kw in RBI_KEYWORDS:
                if kw in clean_text or kw in raw_text:
                    tokens.append(kw)
        except Exception:
            pass
        return tokens, raw_text

    def recognize_currency(self, frame: np.ndarray, lang: str = "en") -> CurrencyRecognitionResponse:
        """
        Main multi-signal recognition pipeline for Indian banknotes and coins.
        CRITICAL: Never identifies a banknote using denomination number alone.
        Combines:
        1. Numeral token
        2. RBI keywords
        3. Color distribution matching RBI specifications
        4. Banknote aspect ratio & geometry
        5. Quality assessment & contradiction penalties
        """
        # 1. Downscale high-resolution frames for fast execution
        h, w = frame.shape[:2]
        max_dim = 800
        if max(h, w) > max_dim:
            scale = max_dim / float(max(h, w))
            proc_frame = cv2.resize(frame, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
        else:
            proc_frame = frame

        # 2. Quality assessment gate
        quality = self.assess_frame_quality(proc_frame)
        if not quality["usable"]:
            return self._build_unknown_response(
                confidence=0.15,
                guidance=quality.get("guidance", "Please hold the note steady and closer to the camera."),
                lang=lang
            )

        # 3. Contour segmentation
        roi, aspect, is_circular, is_segmented = self.segment_currency_region(proc_frame)
        chroma = self.extract_chromatic_features(roi)
        ocr_tokens, raw_ocr = self.extract_ocr_tokens(proc_frame)

        # 4. Run dedicated pipelines for Banknotes and Coins
        note_candidate = self._evaluate_banknote_pipeline(chroma, aspect, ocr_tokens, raw_ocr, is_circular)
        coin_candidate = self._evaluate_coin_pipeline(roi, chroma, aspect, is_circular, ocr_tokens, raw_ocr)

        # 5. Select best candidate based on geometry and confidence
        if is_circular and coin_candidate["confidence"] >= 0.50:
            best_candidate = coin_candidate
        elif not is_circular and note_candidate["confidence"] >= coin_candidate["confidence"]:
            best_candidate = note_candidate
        elif coin_candidate["confidence"] > note_candidate["confidence"]:
            best_candidate = coin_candidate
        else:
            best_candidate = note_candidate

        best_spec = best_candidate["spec"]
        best_conf = best_candidate["confidence"]

        # 6. Apply strict confidence threshold: NEVER GUESS
        if best_conf < CONFIDENCE_THRESHOLD or best_candidate["denom_id"] == "UNKNOWN":
            return self._build_unknown_response(
                confidence=float(best_conf),
                guidance="Please hold the note steady and closer to the camera.",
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

        conf_level = "HIGH" if best_conf >= 0.82 else "MEDIUM"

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

    @staticmethod
    def _matches_token(target: str, ocr_tokens: List[str], raw_text: str) -> bool:
        """Check if target token matches as a distinct word or digit, never as an arbitrary substring."""
        if target in ocr_tokens:
            return True
        pattern = rf"(?<!\d){re.escape(target)}(?!\d)" if target.isdigit() else rf"\b{re.escape(target)}\b"
        return bool(re.search(pattern, raw_text, re.IGNORECASE))

    def _evaluate_banknote_pipeline(
        self,
        chroma: Dict[str, float],
        aspect: float,
        ocr_tokens: List[str],
        raw_ocr: str,
        is_circular: bool
    ) -> Dict[str, Any]:
        """
        Banknote recognition using multi-signal weighted fusion.
        NEVER relies on numeral alone.
        """
        best_denom_id = "UNKNOWN"
        best_spec = None
        best_score = 0.0

        has_rbi = any(kw in ocr_tokens for kw in ["RESERVE", "BANK", "INDIA", "RUPEES", "BHARATIYA", "भारतीय", "रिजर्व"])

        for denom_id, spec in BANKNOTE_PROFILES.items():
            # 1. OCR Numeral and Token Match (Weight: 0.35)
            ocr_score = 0.0
            token_matches = [t for t in spec["tokens"] if self._matches_token(t, ocr_tokens, raw_ocr)]
            if token_matches:
                ocr_score = 0.35

            # 2. Color Profile Match (Weight: 0.35)
            color_score = 0.0
            h_val = chroma["hue"]
            s_val = chroma["sat"]
            v_val = chroma["val"]

            if denom_id == "INR_500_NOTE":
                # Stone Grey: Low saturation (<55) and mid-range brightness
                if s_val < 55 and 55 <= v_val <= 215:
                    color_score = 0.35
                elif s_val < 70:
                    color_score = 0.15
            else:
                h_match = spec["hMin"] <= h_val <= spec["hMax"]
                s_match = s_val >= spec.get("sMin", 0) and s_val <= spec.get("sMax", 255)
                v_match = v_val >= spec.get("vMin", 0) and v_val <= spec.get("vMax", 255)

                if h_match and s_match and v_match:
                    color_score = 0.35
                elif h_match and s_match:
                    color_score = 0.20
                elif h_match:
                    color_score = 0.10

            # 3. Geometry / Aspect Ratio Match (Weight: 0.15)
            geometry_score = 0.0
            if not is_circular:
                if 1.80 <= aspect <= 2.50:
                    geometry_score = 0.15
                elif 1.50 <= aspect <= 2.80:
                    geometry_score = 0.08

            # 4. RBI Keyword Tokens (Weight: 0.15)
            rbi_score = 0.15 if has_rbi else 0.0

            # Combined weighted score
            total_score = ocr_score + color_score + geometry_score + rbi_score

            # 5. CONTRADICTION PENALTY (CRITICAL ACCURACY REQUIREMENT)
            # If OCR numeral is present, but color completely contradicts it, penalize heavily.
            if ocr_score > 0 and color_score == 0.0:
                if s_val > 60:
                    total_score *= 0.20  # Severe penalty for contradiction
                else:
                    total_score *= 0.50

            # If OCR numeral is absent and color is weak, do not claim confidence
            if ocr_score == 0 and color_score < 0.20:
                total_score = min(total_score, 0.40)

            # Circular shape penalizes banknotes
            if is_circular:
                total_score *= 0.30

            confidence = max(0.0, min(0.98, total_score))

            if confidence > best_score:
                best_score = confidence
                best_denom_id = denom_id
                best_spec = spec

        return {
            "denom_id": best_denom_id,
            "spec": best_spec,
            "confidence": best_score
        }

    def _evaluate_coin_pipeline(
        self,
        roi: np.ndarray,
        chroma: Dict[str, float],
        aspect: float,
        is_circular: bool,
        ocr_tokens: List[str],
        raw_ocr: str
    ) -> Dict[str, Any]:
        """
        Dedicated coin recognition pipeline using circularity, metal appearance,
        bimetallic contrast, and numeral verification.
        """
        best_denom_id = "UNKNOWN"
        best_spec = None
        best_score = 0.0

        for denom_id, spec in COIN_PROFILES.items():
            # 1. Shape & Circularity Score (Weight: 0.35)
            shape_score = 0.0
            if is_circular:
                shape_score = 0.35
            elif 0.88 <= aspect <= 1.15:
                shape_score = 0.15

            # 2. Metal Appearance / Color Score (Weight: 0.35)
            metal_score = 0.0
            s_val = chroma["sat"]
            h_val = chroma["hue"]
            v_val = chroma["val"]

            if denom_id == "INR_5_COIN":
                # Golden / Brass
                if 15 <= h_val <= 40 and s_val >= 40:
                    metal_score = 0.35
                elif 12 <= h_val <= 45:
                    metal_score = 0.15
            elif denom_id in ("INR_1_COIN", "INR_2_COIN"):
                # Steel / Silver (Neutral, low saturation)
                if s_val < 50:
                    metal_score = 0.30
                else:
                    metal_score = 0.05
            elif denom_id in ("INR_10_COIN", "INR_20_COIN"):
                # Bi-metallic: Higher variance in saturation and value between core and ring
                if chroma.get("sat_std", 0) > 15 or chroma.get("val_std", 0) > 20:
                    metal_score = 0.35
                else:
                    metal_score = 0.20

            # 3. Numeral Token Match (Weight: 0.30)
            numeral_score = 0.0
            token_matches = [t for t in spec["tokens"] if self._matches_token(t, ocr_tokens, raw_ocr)]
            if token_matches:
                numeral_score = 0.30

            total_score = shape_score + metal_score + numeral_score

            # Non-circular objects cannot be recognized as coins
            if not is_circular:
                total_score *= 0.15

            # Without numeral match or coin keywords, cannot claim high confidence
            if numeral_score == 0.0:
                total_score = min(total_score, 0.45)

            confidence = max(0.0, min(0.96, total_score))

            if confidence > best_score:
                best_score = confidence
                best_denom_id = denom_id
                best_spec = spec

        return {
            "denom_id": best_denom_id,
            "spec": best_spec,
            "confidence": best_score
        }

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
