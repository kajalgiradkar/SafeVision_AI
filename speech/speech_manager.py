from speech.tts import TextToSpeech
from camera.navigation.direction import DirectionDetector
from camera.ai.decision_engine import DecisionEngine


class SpeechManager:

    def __init__(self):
        self.tts = TextToSpeech()
        self.direction = DirectionDetector()
        self.decision = DecisionEngine()

    def describe_objects(self, detected):
        # Force speaking for each scene detection invocation so voice plays every time
        message = self.decision.build_sentence(detected, ignore_memory=True)
        if len(message) == 0:
            return
        print(f"[SpeechManager] Message to speak: {message}")
        try:
            self.tts.speak(message)
        except Exception as e:
            print(f"[SpeechManager] TTS call raised: {e}")