from speech.tts import TextToSpeech

from camera.navigation.direction import DirectionDetector


class SpeechManager:

    def __init__(self):

        self.tts = TextToSpeech()

        self.direction = DirectionDetector()

    def describe_objects(self, detected):

        message = []

        for obj in detected:

            direction = self.direction.get_direction(

                obj["center_x"],

                obj["frame_width"]

            )

            sentence = f"{obj['name']} on your {direction}"

            message.append(sentence)

        final_message = ". ".join(message)

        print(final_message)

        self.tts.speak(final_message)