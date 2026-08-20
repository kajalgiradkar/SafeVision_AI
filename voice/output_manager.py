# voice/output_manager.py
import sys
import time
import threading
from enum import IntEnum
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from multilingual.language_config import SupportedLanguage


class SpeechPriority(IntEnum):
    EMERGENCY = 1
    IMMEDIATE_HAZARD = 2
    NAVIGATION_INSTRUCTION = 3
    ACCESSIBILITY_INFO = 4
    GENERAL_INFO = 5


class VoiceOutputManager:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(VoiceOutputManager, cls).__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self, tts_engine=None, default_language: SupportedLanguage = SupportedLanguage.ENGLISH):
        if getattr(self, "_initialized", False):
            if tts_engine is not None:
                self.tts_engine = tts_engine
            return

        self.tts_engine = tts_engine
        self.current_language: SupportedLanguage = default_language
        self.last_spoken_text: Optional[str] = None
        self._current_priority: SpeechPriority = SpeechPriority.GENERAL_INFO
        self._cooldown_seconds: float = 3.0
        self._phrase_timestamps: dict[str, float] = {}
        self._speech_lock = threading.Lock()
        self._initialized = True

    def set_language(self, language: SupportedLanguage):
        self.current_language = language

    def _get_tts(self):
        if self.tts_engine is not None:
            return self.tts_engine
        try:
            from multilingual.multilingual_tts import MultilingualTTS
            self.tts_engine = MultilingualTTS()
            return self.tts_engine
        except Exception as exc:
            try:
                from speech.tts import TextToSpeech
                self.tts_engine = TextToSpeech()
                return self.tts_engine
            except Exception:
                print(f"[VoiceOutputManager] TTS initialization fallback: {exc}")
                return None

    def speak(
        self,
        text: str,
        priority: SpeechPriority = SpeechPriority.GENERAL_INFO,
        language: Optional[SupportedLanguage] = None,
        force: bool = False
    ) -> bool:
        """Priority-aware and language-aware voice announcement with cooldown protection."""
        if not text or not text.strip():
            return False

        clean_text = text.strip()
        target_lang = language or self.current_language
        current_time = time.time()

        with self._speech_lock:
            # Cooldown suppression for non-emergency repetitive messages
            if not force and priority > SpeechPriority.EMERGENCY:
                last_time = self._phrase_timestamps.get(clean_text, 0)
                if current_time - last_time < self._cooldown_seconds:
                    return False

            self._phrase_timestamps[clean_text] = current_time
            self.last_spoken_text = clean_text
            self._current_priority = priority

            engine = self._get_tts()
            if engine is not None:
                try:
                    # If engine supports language parameter
                    if hasattr(engine, "speak"):
                        import inspect
                        sig = inspect.signature(engine.speak)
                        if "language" in sig.parameters or any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()):
                            return engine.speak(clean_text, language=target_lang)
                        else:
                            engine.speak(clean_text)
                            return True
                    return True
                except Exception as exc:
                    print(f"[VoiceOutputManager] TTS speak error: {exc} - Text: '{clean_text}'")
                    return False
            else:
                print(f"[VoiceOutput - NO TTS] [{target_lang.value}] [{priority.name}] {clean_text}")
                return True

    def repeat(self, language: Optional[SupportedLanguage] = None) -> bool:
        """Repeat the last spoken message."""
        target_lang = language or self.current_language
        if not self.last_spoken_text:
            from multilingual.response_localizer import ResponseLocalizer
            msg = ResponseLocalizer.localize("nothing_to_repeat", target_lang)
            return self.speak(msg, priority=SpeechPriority.GENERAL_INFO, language=target_lang)
        return self.speak(self.last_spoken_text, priority=SpeechPriority.GENERAL_INFO, language=target_lang, force=True)

    def stop(self):
        """Stop active speech output."""
        engine = self._get_tts()
        if engine is not None:
            if hasattr(engine, "pyttsx3_engine") and engine.pyttsx3_engine is not None:
                try:
                    engine.pyttsx3_engine.stop()
                except Exception:
                    pass
            elif hasattr(engine, "engine") and engine.engine is not None:
                try:
                    engine.engine.stop()
                except Exception:
                    pass
