from .memory_engine import MemoryEngine
from .hazard_engine import HazardEngine


class DecisionEngine:

    def __init__(self):

        self.memory = MemoryEngine()

        self.hazard = HazardEngine()

    def build_sentence(self, detected, ignore_memory=False):

        sentences = []

        for obj in detected:

            name = obj["name"]

            if not ignore_memory:
                if not self.memory.should_speak(name):
                    continue

            direction = obj.get("direction")
            if direction is None:
                direction = "ahead"

            if self.hazard.is_hazard(name):
                distance = obj.get("distance", "unknown")
                sentence = (
                    f"Warning! {name} is {distance} on your {direction}"
                )
            else:
                distance = obj.get("distance", "unknown")
                sentence = f"{name} is {distance} on your {direction}"

            sentences.append(sentence)

            # If we're ignoring memory checks (forced speak), still update the timestamp
            if ignore_memory:
                try:
                    self.memory.touch(name)
                except Exception:
                    pass

        return ". ".join(sentences)