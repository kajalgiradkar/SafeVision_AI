# voice/output_manager.py
"""
SafeVision AI — Voice Output Manager with Prioritized Queue and Preemption.
Ensures single-channel speech output, emergency preemption, cooldown suppression,
and unfragmented natural sentence delivery.
"""
import sys
import time
import queue
import threading
from dataclasses import dataclass, field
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


@dataclass(order=True)
class QueuedSpeechItem:
    priority: int
    timestamp: float
    sequence_id: int
    text: str = field(compare=False)
    language: SupportedLanguage = field(compare=False)
    force: bool = field(compare=False, default=False)


class VoiceOutputManager:
    _instance = None
    _lock = threading.Lock()

    @classmethod
    def reset_instance(cls):
        """Reset singleton instance (useful for clean unit testing)."""
        with cls._lock:
            if cls._instance is not None:
                cls._instance._phrase_timestamps.clear()
                cls._instance.last_spoken_text = None
            cls._instance = None

    def __new__(cls, *args, **kwargs):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(VoiceOutputManager, cls).__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self, tts_engine=None, default_language: SupportedLanguage = SupportedLanguage.ENGLISH, async_queue: bool = False):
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

        # Prioritized Speech Queue
        self._speech_queue: queue.PriorityQueue[QueuedSpeechItem] = queue.PriorityQueue()
        self._seq_counter: int = 0
        self._seq_lock = threading.Lock()
        self._is_speaking = False
        self._current_speaking_priority: Optional[SpeechPriority] = None

        # Background worker for asynchronous queue processing
        self._worker_running = False
        self._worker_thread: Optional[threading.Thread] = None
        self._stop_worker_event = threading.Event()

        self._initialized = True
        if async_queue:
            self.start_queue_worker()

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

    def start_queue_worker(self):
        """Start single background worker thread for non-blocking speech playback."""
        with self._speech_lock:
            if self._worker_running:
                return
            self._worker_running = True
            self._stop_worker_event.clear()
            self._worker_thread = threading.Thread(
                target=self._queue_worker_loop,
                name="SafeVision-TTS-QueueWorker",
                daemon=True
            )
            self._worker_thread.start()

    def stop_queue_worker(self):
        """Stop background speech worker thread."""
        with self._speech_lock:
            if not self._worker_running:
                return
            self._worker_running = False
            self._stop_worker_event.set()

        # Send poison pill item to unblock queue get
        self._speech_queue.put(QueuedSpeechItem(
            priority=-999,
            timestamp=time.time(),
            sequence_id=0,
            text="__POISON_PILL__",
            language=self.current_language
        ))

        if self._worker_thread and self._worker_thread.is_alive():
            self._worker_thread.join(timeout=2.0)
        self._worker_thread = None

    def _queue_worker_loop(self):
        """Dedicated worker executing speech one-by-one from the priority queue."""
        while not self._stop_worker_event.is_set():
            try:
                item = self._speech_queue.get(timeout=1.0)
                if item.text == "__POISON_PILL__":
                    self._speech_queue.task_done()
                    break

                self._current_speaking_priority = SpeechPriority(item.priority)
                self._is_speaking = True
                self._dispatch_speak(item.text, item.language)
                self._is_speaking = False
                self._current_speaking_priority = None
                self._speech_queue.task_done()
            except queue.Empty:
                continue
            except Exception as e:
                self._is_speaking = False
                self._current_speaking_priority = None
                print(f"[VoiceOutputManager] Worker error: {e}")

    def _preempt_lower_priority_speech(self):
        """
        Emergency preemption:
        Flush lower-priority queued items and interrupt active speech if it's lower priority.
        """
        # 1. Drain lower priority items from queue
        retained = []
        while not self._speech_queue.empty():
            try:
                item = self._speech_queue.get_nowait()
                if item.priority <= SpeechPriority.IMMEDIATE_HAZARD:
                    retained.append(item)
                self._speech_queue.task_done()
            except queue.Empty:
                break

        for item in retained:
            self._speech_queue.put(item)

        # 2. Stop active engine if playing lower-priority message
        if self._is_speaking and self._current_speaking_priority is not None:
            if self._current_speaking_priority > SpeechPriority.IMMEDIATE_HAZARD:
                self.stop()

    def speak(
        self,
        text: str,
        priority: SpeechPriority = SpeechPriority.GENERAL_INFO,
        language: Optional[SupportedLanguage] = None,
        force: bool = False
    ) -> bool:
        """
        Priority-aware and language-aware voice announcement with cooldown protection.
        Synchronous direct dispatch when worker is off (for tests/fast calls),
        or queued dispatch when async worker is active.
        """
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

            # Emergency Preemption
            if priority <= SpeechPriority.IMMEDIATE_HAZARD:
                self._preempt_lower_priority_speech()

            # If async queue worker is active, push to queue
            if self._worker_running:
                with self._seq_lock:
                    self._seq_counter += 1
                    seq_id = self._seq_counter

                item = QueuedSpeechItem(
                    priority=int(priority),
                    timestamp=current_time,
                    sequence_id=seq_id,
                    text=clean_text,
                    language=target_lang,
                    force=force
                )
                self._speech_queue.put(item)
                return True

            # Synchronous direct speech mode
            return self._dispatch_speak(clean_text, target_lang)

    def _dispatch_speak(self, clean_text: str, target_lang: SupportedLanguage) -> bool:
        """Directly invokes the underlying TTS engine in an unfragmented manner."""
        engine = self._get_tts()
        if engine is not None:
            try:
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
            print(f"[VoiceOutput - NO TTS] [{target_lang.value}] [{self._current_priority.name}] {clean_text}")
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
        """Stop active speech output immediately."""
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
