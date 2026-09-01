# multilingual/stt_normalizer.py
"""
SafeVision AI — Multilingual STT Normalization and Fuzzy Matching Layer.
Handles transcription variations, missing/extra spaces, Devanagari phonetic variants,
Roman Hindi/Marathi variations, and confidence thresholding.
"""
import re
import unicodedata
from difflib import SequenceMatcher
from typing import Optional, Tuple, List, Dict, Any

from multilingual.language_config import SupportedLanguage


class STTNormalizer:
    """
    Normalizes speech-to-text output and provides confidence-aware fuzzy matching.
    """

    # Common concatenated compound words produced by Indic STT engines
    CONCATENATED_REPAIRS: List[Tuple[re.Pattern, str]] = [
        # Marathi repairs
        (re.compile(r"^पुष्टीकर$", re.IGNORECASE), "पुष्टी कर"),
        (re.compile(r"^पुष्टीकरा$", re.IGNORECASE), "पुष्टी करा"),
        (re.compile(r"^पुष्टिकरा$", re.IGNORECASE), "पुष्टी करा"),
        (re.compile(r"^पुष्टिकरण$", re.IGNORECASE), "पुष्टी करा"),
        (re.compile(r"^मदतकर$", re.IGNORECASE), "मदत कर"),
        (re.compile(r"^मदतकरा$", re.IGNORECASE), "मदत करा"),
        (re.compile(r"^रद्दकर$", re.IGNORECASE), "रद्द कर"),
        (re.compile(r"^रद्दकरा$", re.IGNORECASE), "रद्द करा"),
        (re.compile(r"^रद्दकरण$", re.IGNORECASE), "रद्द करा"),
        (re.compile(r"^नेव्हिगेशनथांबवा$", re.IGNORECASE), "नेव्हिगेशन थांबवा"),
        (re.compile(r"^नेव्हिगेशनबंदकरा$", re.IGNORECASE), "नेव्हिगेशन बंद करा"),
        (re.compile(r"^पुन्हासांगा$", re.IGNORECASE), "पुन्हा सांगा"),
        (re.compile(r"^परतबोला$", re.IGNORECASE), "परत बोला"),
        (re.compile(r"^मीकुठेआहे$", re.IGNORECASE), "मी कुठे आहे"),
        # Hindi repairs
        (re.compile(r"^पुष्टिकर$", re.IGNORECASE), "पुष्टि कर"),
        (re.compile(r"^पुष्टिकरो$", re.IGNORECASE), "पुष्टि करो"),
        (re.compile(r"^पुष्टिकरे$", re.IGNORECASE), "पुष्टि करें"),
        (re.compile(r"^पुष्टीकरण$", re.IGNORECASE), "पुष्टि करें"),
        (re.compile(r"^मददकर$", re.IGNORECASE), "मदद कर"),
        (re.compile(r"^मददकरो$", re.IGNORECASE), "मदद करो"),
        (re.compile(r"^मददकरें$", re.IGNORECASE), "मदद करें"),
        (re.compile(r"^रद्दकरो$", re.IGNORECASE), "रद्द करो"),
        (re.compile(r"^रद्दकरें$", re.IGNORECASE), "रद्द करें"),
        (re.compile(r"^नेविगेशनरोको$", re.IGNORECASE), "नेविगेशन रोको"),
        (re.compile(r"^नेविगेशनबंदकरो$", re.IGNORECASE), "नेविगेशन बंद करो"),
        (re.compile(r"^दोहराओना$", re.IGNORECASE), "दोहराओ"),
        (re.compile(r"^फिरसेबोलो$", re.IGNORECASE), "फिर से बोलो"),
        (re.compile(r"^मैकहाँहूँ$", re.IGNORECASE), "मैं कहाँ हूँ"),
        (re.compile(r"^मैकहाहू$", re.IGNORECASE), "मैं कहाँ हूँ"),
        (re.compile(r"^मैंकहाँहूँ$", re.IGNORECASE), "मैं कहाँ हूँ"),
        (re.compile(r"^रास्ताबताओ$", re.IGNORECASE), "रास्ता बताओ"),
        (re.compile(r"^स्थानबताओ$", re.IGNORECASE), "स्थान बताओ"),
        # Roman repairs
        (re.compile(r"^pushtikar$", re.IGNORECASE), "pushti kar"),
        (re.compile(r"^pushtikara$", re.IGNORECASE), "pushti kara"),
        (re.compile(r"^pushtikaro$", re.IGNORECASE), "pushti karo"),
        (re.compile(r"^pushtikare$", re.IGNORECASE), "pushti kare"),
        (re.compile(r"^madatkar$", re.IGNORECASE), "madat kar"),
        (re.compile(r"^madatkara$", re.IGNORECASE), "madat kara"),
        (re.compile(r"^madadkar$", re.IGNORECASE), "madad kar"),
        (re.compile(r"^madadkaro$", re.IGNORECASE), "madad karo"),
        (re.compile(r"^raddakar$", re.IGNORECASE), "radda kar"),
        (re.compile(r"^raddakara$", re.IGNORECASE), "radda kara"),
        (re.compile(r"^raddkar$", re.IGNORECASE), "radd kar"),
        (re.compile(r"^raddkare$", re.IGNORECASE), "radd kare"),
        (re.compile(r"^mainkahanhun$", re.IGNORECASE), "main kahan hun"),
        (re.compile(r"^mikutheahe$", re.IGNORECASE), "mi kuthe aahe"),
        (re.compile(r"^mikutheaahe$", re.IGNORECASE), "mi kuthe aahe"),
        (re.compile(r"^whereami$", re.IGNORECASE), "where am i"),
        (re.compile(r"^stopnavigation$", re.IGNORECASE), "stop navigation"),
    ]

    # Devanagari character equivalences commonly transposed by STT
    DEVANAGARI_NORMALIZATIONS: List[Tuple[str, str]] = [
        ("हिन्दी", "हिंदी"),
        ("कन्फर्म", "कन्फर्म"),
        ("कन्फ़र्म", "कन्फर्म"),
        ("इमर्जन्सी", "इमरजेंसी"),
        ("इमर्जेंसी", "इमरजेंसी"),
        ("नैविगेशन", "नेविगेशन"),
        ("नैव्हिगेशन", "नेव्हिगेशन"),
        ("मे कहा हू", "मैं कहाँ हूँ"),
        ("मै कहा हू", "मैं कहाँ हूँ"),
        ("कहा हू", "कहाँ हूँ"),
    ]


    @classmethod
    def normalize(cls, text: Optional[str]) -> str:
        """
        Normalize text:
        - NFC unicode canonical composition
        - Remove unwanted punctuation while preserving alphabets, digits, devanagari
        - Normalize internal whitespace
        - Apply compound repair patterns
        """
        if not text or not isinstance(text, str):
            return ""

        # 1. Unicode NFC normalization
        normalized = unicodedata.normalize("NFC", text.strip())

        # 2. Punctuation cleaning (keep spaces, alphanumeric, and Devanagari range)
        # Strip ? ! . , : ; " ' ` ~ @ # $ % ^ & * ( ) _ + = / \ | < > { } [ ] -
        cleaned = re.sub(r"[?!.,:;\"\'`~@#$%^&*()_+=/\\|<>{}[\]\-\u0964\u0965]", " ", normalized)
        # Collapse multiple spaces
        cleaned = " ".join(cleaned.split())

        # 3. Known Devanagari word unifications
        for src, dst in cls.DEVANAGARI_NORMALIZATIONS:
            cleaned = cleaned.replace(src, dst)

        # 4. Check concatenated compound repairs
        # First check whole string
        for pattern, replacement in cls.CONCATENATED_REPAIRS:
            if pattern.match(cleaned):
                cleaned = replacement
                break

        # Also check word-by-word if text has multiple tokens
        tokens = cleaned.split(" ")
        repaired_tokens = []
        for token in tokens:
            repaired = token
            for pattern, replacement in cls.CONCATENATED_REPAIRS:
                if pattern.match(token):
                    repaired = replacement
                    break
            repaired_tokens.append(repaired)
        cleaned = " ".join(repaired_tokens)

        return cleaned.strip()

    @classmethod
    def similarity(cls, s1: str, s2: str) -> float:
        """
        Calculate string similarity between 0.0 and 1.0 using SequenceMatcher
        with whitespace normalization and lowercase comparison.
        """
        s1_clean = " ".join(s1.lower().split())
        s2_clean = " ".join(s2.lower().split())
        if not s1_clean or not s2_clean:
            return 1.0 if s1_clean == s2_clean else 0.0
        if s1_clean == s2_clean:
            return 1.0
        return SequenceMatcher(None, s1_clean, s2_clean).ratio()

    @classmethod
    def fuzzy_match_command(
        cls,
        text: str,
        candidates: List[str],
        high_threshold: float = 0.84,
        medium_threshold: float = 0.65
    ) -> Tuple[Optional[str], float, str]:
        """
        Match text against candidate phrases.
        Returns:
            (best_candidate, best_score, confidence_level)
            confidence_level is 'HIGH', 'MEDIUM', or 'LOW'.
        """
        norm_text = cls.normalize(text).lower()
        if not norm_text:
            return None, 0.0, "LOW"

        best_cand = None
        best_score = 0.0

        for cand in candidates:
            cand_norm = cls.normalize(cand).lower()
            # Exact match
            if norm_text == cand_norm:
                return cand, 1.0, "HIGH"

            # Substring match if full phrase matches start or end
            if norm_text.startswith(cand_norm) or norm_text.endswith(cand_norm):
                ratio = len(cand_norm) / float(max(len(norm_text), len(cand_norm)))
                if ratio > best_score:
                    best_score = max(ratio, 0.90)
                    best_cand = cand
                continue

            # Sequence similarity
            score = cls.similarity(norm_text, cand_norm)
            if score > best_score:
                best_score = score
                best_cand = cand

        if best_score >= high_threshold:
            confidence = "HIGH"
        elif best_score >= medium_threshold:
            confidence = "MEDIUM"
        else:
            confidence = "LOW"

        return best_cand, best_score, confidence
