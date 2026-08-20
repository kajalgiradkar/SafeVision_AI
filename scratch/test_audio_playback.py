import sys
import os
import tempfile
import subprocess
import time

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from gtts import gTTS
from multilingual.multilingual_tts import MultilingualTTS
from multilingual.language_config import SupportedLanguage

print("1. Initializing MultilingualTTS...")
tts = MultilingualTTS()

print("2. Testing English speech...")
res_en = tts.speak("Testing English voice output.", language=SupportedLanguage.ENGLISH)
print("English speech result:", res_en)

print("3. Testing Hindi neural speech via gTTS...")
res_hi = tts.speak("नमस्ते, सेफविज़न एआई में आपका स्वागत है।", language=SupportedLanguage.HINDI)
print("Hindi speech result:", res_hi)

print("4. Testing Marathi neural speech via gTTS...")
res_mr = tts.speak("नमस्कार, सेफव्हिजन एआय मध्ये आपले स्वागत आहे.", language=SupportedLanguage.MARATHI)
print("Marathi speech result:", res_mr)

print("ALL AUDIO PLAYBACK TESTS COMPLETE.")
