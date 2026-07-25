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

        try:
            self.engine = pyttsx3.init()
            self.engine.setProperty("rate", 170)
            self.engine.setProperty("volume", 1)
        except Exception as e:
            self.engine = None
            print(f"Warning: failed to initialize pyttsx3: {e}")

    def speak(self, text):
        if self.engine is None:
            # Fallback: print the message so user still sees output
            print(f"[TTS disabled] {text}")
            return

        try:
            print(f"[TTS] Speaking: {text}")
            # If the engine is busy, try to stop it first
            try:
                if hasattr(self.engine, "isBusy") and self.engine.isBusy():
                    print("[TTS] Engine busy; stopping current speech.")
                    try:
                        self.engine.stop()
                    except Exception as stop_e:
                        print(f"[TTS] Engine stop failed: {stop_e}")
            except Exception:
                pass

            self.engine.say(text)
            self.engine.runAndWait()
            print("[TTS] Done")
        except Exception as e:
            print(f"Warning: TTS speak failed: {e}")
            # Try to reinitialize engine once and retry
            if pyttsx3 is not None:
                try:
                    print("[TTS] Attempting reinitialization of engine and retry...")
                    self.engine = pyttsx3.init()
                    self.engine.say(text)
                    self.engine.runAndWait()
                    print("[TTS] Done after reinit")
                    return
                except Exception as e2:
                    print(f"[TTS] Retry failed: {e2}")