import time

try:
    import pyttsx3
except Exception:
    pyttsx3 = None


class TextToSpeech:

    def __init__(self):
        if pyttsx3 is None:
            self.engine = None
            print("Warning: pyttsx3 not installed; TTS disabled.")
            return

        self.engine = None

    def _create_engine(self):
        try:
            engine = pyttsx3.init()
            engine.setProperty("rate", 170)
            engine.setProperty("volume", 1)
            return engine
        except Exception as e:
            print(f"Warning: failed to initialize pyttsx3: {e}")
            return None

    def speak(self, text):
        if pyttsx3 is None:
            print(f"[TTS disabled] {text}")
            return

        engine = self._create_engine()
        if engine is None:
            print(f"[TTS disabled] {text}")
            return

        try:
            print(f"[TTS] Speaking: {text}")
            engine.say(text)
            engine.runAndWait()
            try:
                time.sleep(0.12)
            except Exception:
                pass
            print("[TTS] Done")
        except Exception as e:
            print(f"Warning: TTS speak failed: {e}")
            try:
                engine.stop()
            except Exception:
                pass
            try:
                engine = self._create_engine()
                if engine is not None:
                    engine.say(text)
                    engine.runAndWait()
                    try:
                        time.sleep(0.12)
                    except Exception:
                        pass
                    print("[TTS] Done after reinit")
            except Exception as e2:
                print(f"[TTS] Retry failed: {e2}")
        finally:
            try:
                engine.stop()
            except Exception:
                pass
