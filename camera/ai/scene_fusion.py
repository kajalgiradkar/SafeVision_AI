from collections import Counter
from camera.ai.priority_engine import PriorityEngine

class SceneFusion:

    def __init__(self):
        self.priority = PriorityEngine()

    def fuse(self, caption, detected_objects):

        # Remove duplicate object names
        objects = list(dict.fromkeys(detected_objects))
        objects = self.priority.prioritize(
            list(dict.fromkeys(detected_objects))
        )
        caption = caption.strip()

        if caption == "":
            caption = "The surroundings could not be understood."

        description = caption

        missing = []

        caption_lower = caption.lower()

        # Add objects that BLIP didn't mention
        for obj in objects:

          object_name = obj["name"]

        if object_name.lower() not in caption_lower:

            missing.append(object_name)

        if len(missing) > 0:

            description += "\n\nDetected nearby objects: "

            description += ", ".join(missing)

            description += "."

        return description