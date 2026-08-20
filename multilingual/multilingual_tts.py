# multilingual/multilingual_tts.py
import os
import sys
import tempfile
import subprocess
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from multilingual.language_config import SupportedLanguage

try:
    import pyttsx3
except Exception:
    pyttsx3 = None

try:
    from gtts import gTTS
except Exception:
    gTTS = None


class MultilingualTTS:
    def __init__(self):
        self.pyttsx3_engine = None
        if pyttsx3 is not None:
            try:
                self.pyttsx3_engine = pyttsx3.init()
                self.pyttsx3_engine.setProperty("rate", 160)
                self.pyttsx3_engine.setProperty("volume", 1)
            except Exception as e:
                print(f"[MultilingualTTS] Warning: pyttsx3 init failed: {e}")

    def speak(self, text: str, language: SupportedLanguage = SupportedLanguage.ENGLISH) -> bool:
        """Speak text in specified language using gTTS for Indic languages or pyttsx3 for offline English."""
        if not text or not text.strip():
            return False

        clean_text = text.strip()
        try:
            print(f"[MultilingualTTS - {language.value}] Speaking: {clean_text}")
        except Exception:
            pass

        # 1. For Hindi and Marathi, attempt gTTS for natural neural pronunciation
        if language in (SupportedLanguage.HINDI, SupportedLanguage.MARATHI) and gTTS is not None:
            lang_code = "hi" if language == SupportedLanguage.HINDI else "mr"
            try:
                tts = gTTS(text=clean_text, lang=lang_code, slow=False)
                with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as fp:
                    temp_path = fp.name.replace("\\", "/")
                tts.save(temp_path)

                # Play generated MP3 via Windows Media Player in background PowerShell command
                try:
                    ps_script = (
                        f"Add-Type -AssemblyName presentationCore; "
                        f"$player = New-Object system.windows.media.mediaplayer; "
                        f"$player.open([System.Uri]::new('{temp_path}')); "
                        f"$player.Play(); "
                        f"Start-Sleep -Milliseconds 1500"
                    )
                    subprocess.run(
                        ["powershell", "-NoProfile", "-Command", ps_script],
                        capture_output=True,
                        timeout=5
                    )
                except Exception:
                    pass

                try:
                    if os.path.exists(temp_path):
                        os.remove(temp_path)
                except Exception:
                    pass

                return True
            except Exception as gtts_err:
                print(f"[MultilingualTTS] gTTS audio generation fallback: {gtts_err}")

        # 2. Pyttsx3 offline speech
        if self.pyttsx3_engine is not None:
            try:
                try:
                    if hasattr(self.pyttsx3_engine, "isBusy") and self.pyttsx3_engine.isBusy():
                        self.pyttsx3_engine.stop()
                except Exception:
                    pass

                self.pyttsx3_engine.say(clean_text)
                self.pyttsx3_engine.runAndWait()
                return True
            except Exception as pyttsx_err:
                print(f"[MultilingualTTS] pyttsx3 speak failed: {pyttsx_err}")

        # 3. Fallback print
        try:
            print(f"[TTS Fallback Console] [{language.value}] {clean_text}")
        except Exception:
            pass
        return True
