# multilingual/language_detector.py
import re
from typing import Optional
from multilingual.language_config import SupportedLanguage, normalize_language


class LanguageDetector:
    # Marathi specific keywords (Devanagari)
    MARATHI_DEVANAGARI = [
        r"मराठी", r"आहे", r"आहेत", r"करा", r"सांगा", r"कुठे", r"थांबा", r"धोका",
        r"वाचवा", r"रस्ता", r"मार्ग", r"बोला", r"नाही", r"होय", r"हो", r"माझे", r"माझी", r"माझा",
        r"कसे", r"कशी", r"पहा", r"दाखवा", r"चालू", r"कडे", r"घेऊन", r"चला", r"पुन्हा", r"परत", r"पुढे",
        r"समोर", r"वर्णन", r"आणीबाणी", r"पुष्टी", r"रद्द", r"पाठवा", r"नको", r"मला", r"मी",
        r"जायचं", r"जायचे", r"चौकला"
    ]

    # Hindi specific keywords (Devanagari)
    HINDI_DEVANAGARI = [
        r"हिंदी", r"हिन्दी", r"है", r"हैं", r"हूँ", r"हूं", r"करो", r"करें", r"करिए", r"बताओ",
        r"बताइए", r"कहाँ", r"कहा", r"किधर", r"रुको", r"रुक", r"खतरा", r"बचाओ", r"रास्ता", r"मार्ग",
        r"नहीं", r"ना", r"हाँ", r"हां", r"मेरा", r"मेरी", r"मेरे", r"मुझे", r"मुझको", r"हम",
        r"देखो", r"दिखाओ", r"दिख", r"शुरू", r"चलो", r"चलें", r"चलिए", r"जाओ", r"दोहराओ", r"दोबारा", r"आसपास",
        r"आगे", r"सामने", r"आपातकाल", r"पुष्टि", r"रद्द", r"भेजो", r"भेज", r"जाना"
    ]

    # Phonetic Romanized Hindi patterns
    HINDI_ROMAN = [
        r"\bhindi\b", r"\bmadad\b", r"\bbachao\b", r"\bbachaoo\b", r"\bkahan\b", r"\bkaha\b",
        r"\bkahin\b", r"\bkidhar\b", r"\bbatao\b", r"\bbataiye\b", r"\bruko\b", r"\bruk\b",
        r"\bkhatra\b", r"\bmeri\b", r"\bmera\b", r"\bmere\b", r"\bmain\b", r"\bmai\b",
        r"\bmujhe\b", r"\bmujhko\b", r"\bhum\b", r"\bham\b", r"\bhamara\b", r"\bhai\b",
        r"\bhain\b", r"\bhun\b", r"\bhoon\b", r"\bhu\b", r"\bkya\b", r"\bkaun\b",
        r"\bkaise\b", r"\bkaro\b", r"\bkaren\b", r"\bkariye\b", r"\bkare\b", r"\bchalo\b",
        r"\bchaliye\b", r"\bjao\b", r"\bjaiye\b", r"\bbhejo\b", r"\bbhej\b", r"\bdobara\b",
        r"\bphir\b", r"\bphirse\b", r"\bwapas\b", r"\bvapas\b", r"\baaspass\b", r"\baaspas\b",
        r"\baage\b", r"\bsamne\b", r"\bdekho\b", r"\bdekh\b", r"\bdikh\b", r"\braha\b",
        r"\brahi\b", r"\brahe\b", r"\bshuru\b", r"\baapatkal\b", r"\baapat\b", r"\bhaan\b",
        r"\bbolo\b", r"\ble\b", r"\bjana\b"
    ]

    # Phonetic Romanized Marathi patterns
    MARATHI_ROMAN = [
        r"\bmarathi\b", r"\bmarathit\b", r"\bmadat\b", r"\bvachva\b", r"\bvachwa\b", r"\bbachva\b",
        r"\bkuthe\b", r"\bkothe\b", r"\baahe\b", r"\bahe\b", r"\baahet\b", r"\bahet\b",
        r"\bsanga\b", r"\bsang\b", r"\bthamba\b", r"\bthamb\b", r"\bthambva\b", r"\bdhoka\b",
        r"\bmajhi\b", r"\bmazi\b", r"\bmaje\b", r"\bmajhe\b", r"\bmaze\b", r"\bamche\b",
        r"\bmala\b", r"\bmi\b", r"\bmee\b", r"\baamhi\b", r"\bkay\b", r"\bkahi\b",
        r"\bkase\b", r"\bkashi\b", r"\bkara\b", r"\bkarava\b", r"\bkarave\b", r"\bchala\b",
        r"\bkade\b", r"\bkadhe\b", r"\bgheun\b", r"\bdakhva\b", r"\bdakhav\b", r"\bdakhwa\b",
        r"\bparat\b", r"\bpunha\b", r"\bpudhe\b", r"\bpudhey\b", r"\bsamor\b", r"\baanibani\b",
        r"\banibani\b", r"\bpushti\b", r"\bradda\b", r"\bhoy\b", r"\bnako\b", r"\bpathva\b",
        r"\bpathwa\b", r"\bmhanalat\b", r"\bjaycha\b", r"\bjayche\b"
    ]

    # English specific keywords
    ENGLISH_WORDS = [
        r"\benglish\b", r"\bwhere\b", r"\bam\b", r"\bi\b", r"\bwhat\b", r"\bnavigate\b",
        r"\bnavigation\b", r"\bto\b", r"\bhelp\b", r"\bme\b", r"\bemergency\b", r"\bahead\b",
        r"\bdescribe\b", r"\bsurroundings\b", r"\bstop\b", r"\brepeat\b", r"\bshow\b",
        r"\bfind\b", r"\broute\b", r"\btake\b", r"\btell\b", r"\bmy\b", r"\blocation\b",
        r"\byes\b", r"\bno\b", r"\bcancel\b", r"\bconfirm\b", r"\bcurrent\b", r"\bstatus\b",
        r"\bexit\b", r"\bquit\b", r"\bplease\b", r"\bhow\b", r"\bare\b", r"\byou\b",
        r"\bgo\b", r"\bgoto\b", r"\buse\b", r"\bspeak\b", r"\bin\b"
    ]

    HINDI_PHONETIC = HINDI_ROMAN
    MARATHI_PHONETIC = MARATHI_ROMAN

    @classmethod
    def detect(cls, text: Optional[str], default: SupportedLanguage = SupportedLanguage.ENGLISH) -> SupportedLanguage:
        """Detect language from text content."""
        if not text or not text.strip():
            return default

        clean = text.strip()

        # 1. Check for Devanagari script (\u0900 - \u097F)
        devanagari_chars = re.findall(r"[\u0900-\u097F]", clean)
        if len(devanagari_chars) > 0:
            clean_lower = clean.lower()

            # Check Marathi markers
            marathi_score = sum(1 for pat in cls.MARATHI_DEVANAGARI if re.search(pat, clean_lower))
            hindi_score = sum(1 for pat in cls.HINDI_DEVANAGARI if re.search(pat, clean_lower))

            if marathi_score > hindi_score:
                return SupportedLanguage.MARATHI
            elif hindi_score > marathi_score:
                return SupportedLanguage.HINDI

            # If tied or single generic word, inspect explicit language switch words
            if "मराठी" in clean:
                return SupportedLanguage.MARATHI
            if "हिंदी" in clean or "हिन्दी" in clean:
                return SupportedLanguage.HINDI

            # Default Devanagari to Hindi if unspecified
            return SupportedLanguage.HINDI

        # 2. Check Romanized / English text
        clean_lower = clean.lower()
        clean_lower = re.sub(r"[?!.,:;\"\'`~@#$%^&*()_+=/\\|<>{}[\]]", " ", clean_lower)
        clean_lower = f" {clean_lower} "

        marathi_score = sum(1 for pat in cls.MARATHI_ROMAN if re.search(pat, clean_lower))
        hindi_score = sum(1 for pat in cls.HINDI_ROMAN if re.search(pat, clean_lower))
        english_score = sum(1 for pat in cls.ENGLISH_WORDS if re.search(pat, clean_lower))

        if marathi_score > hindi_score and marathi_score > english_score:
            return SupportedLanguage.MARATHI
        elif hindi_score > marathi_score and hindi_score > english_score:
            return SupportedLanguage.HINDI
        elif english_score > hindi_score and english_score > marathi_score:
            return SupportedLanguage.ENGLISH
        elif marathi_score > 0 and marathi_score == hindi_score and marathi_score >= english_score:
            return default if default in (SupportedLanguage.HINDI, SupportedLanguage.MARATHI) else SupportedLanguage.HINDI
        elif hindi_score > 0 and hindi_score >= english_score:
            return SupportedLanguage.HINDI
        elif marathi_score > 0 and marathi_score >= english_score:
            return SupportedLanguage.MARATHI
        elif english_score > 0:
            return SupportedLanguage.ENGLISH

        return default
