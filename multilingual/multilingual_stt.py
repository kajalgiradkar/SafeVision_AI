# multilingual/multilingual_stt.py
import sys
from pathlib import Path
from typing import Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from multilingual.language_config import SupportedLanguage, normalize_language
from multilingual.language_detector import LanguageDetector

try:
    import speech_recognition as sr
except Exception:
    sr = None


class MultilingualSTT:
    def __init__(self, default_language: SupportedLanguage = SupportedLanguage.ENGLISH):
        self.current_language: SupportedLanguage = default_language
        self.recognizer = sr.Recognizer() if sr is not None else None

    def set_language(self, language: SupportedLanguage):
        self.current_language = language

    def listen(
        self,
        prompt: Optional[str] = None,
        language: Optional[SupportedLanguage] = None,
        max_attempts: int = 2
    ) -> Tuple[Optional[str], SupportedLanguage]:
        """Capture microphone audio and transcribe with language awareness."""
        target_lang = language or self.current_language

        if self.recognizer is None or sr is None:
            print("[MultilingualSTT] speech_recognition is not available.")
            return None, target_lang

        attempt = 0
        while attempt < max_attempts:
            attempt += 1
            try:
                with sr.Microphone() as source:
                    if prompt:
                        print(f"[STT - {target_lang.value}] {prompt}")
                    print(f"Listening ({target_lang.value})...")
                    self.recognizer.adjust_for_ambient_noise(source, duration=0.4)
                    audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=8)
            except Exception as exc:
                print(f"[MultilingualSTT] Microphone error: {exc}")
                continue

            # Multi-pass recognition: Primary target language first, then fallback candidates if needed
            languages_to_try = [target_lang.value]
            for candidate in [SupportedLanguage.ENGLISH.value, SupportedLanguage.HINDI.value, SupportedLanguage.MARATHI.value]:
                if candidate not in languages_to_try:
                    languages_to_try.append(candidate)

            for lang_code in languages_to_try:
                try:
                    text = self.recognizer.recognize_google(audio, language=lang_code)
                    if text and text.strip():
                        detected_lang = LanguageDetector.detect(text, default=normalize_language(lang_code))
                        print(f"[MultilingualSTT Recognized] '{text}' (lang={detected_lang.value})")
                        return text, detected_lang
                except (sr.UnknownValueError, sr.RequestError):
                    continue

        return None, target_lang
