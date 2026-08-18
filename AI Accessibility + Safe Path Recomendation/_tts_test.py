from speech.tts import TextToSpeech
import time

tts = TextToSpeech()
for msg in ["First message.", "Second message.", "Third message."]:
    print('Speaking:', msg)
    tts.speak(msg)
    time.sleep(0.5)
