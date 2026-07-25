import speech_recognition as sr


class SpeechInput:

    def __init__(self):
        self.recognizer = sr.Recognizer()

    def listen(self):

        with sr.Microphone() as source:

            print("\nListening...")
            print("Please say your destination.\n")

            self.recognizer.adjust_for_ambient_noise(source)

            audio = self.recognizer.listen(source)

        try:

            destination = self.recognizer.recognize_google(audio)

            print(f"Destination: {destination}")

            return destination

        except sr.UnknownValueError:

            print("Sorry, I could not understand.")

            return None

        except sr.RequestError:

            print("Internet connection required.")

            return None