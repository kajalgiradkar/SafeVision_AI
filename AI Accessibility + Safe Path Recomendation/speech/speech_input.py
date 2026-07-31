import speech_recognition as sr


class SpeechInput:

    def __init__(self):
        self.recognizer = sr.Recognizer()

    def listen(self, prompt=None, max_attempts=3):
        attempt = 0

        while attempt < max_attempts:
            attempt += 1
            with sr.Microphone() as source:
                if prompt:
                    print(prompt)
                print("Listening...")
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                try:
                    audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=8)
                except Exception as exc:
                    print(f"Listening error: {exc}")
                    continue

            try:
                text = self.recognizer.recognize_google(audio)
                print(f"Recognized: {text}")
                return text
            except sr.UnknownValueError:
                print("Sorry, I could not understand.")
                if attempt < max_attempts:
                    print("Please say that again.")
            except sr.RequestError:
                print("Speech recognition service error. Internet connection required.")
                return None

        return None