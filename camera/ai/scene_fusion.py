from collections import Counter
if __package__:
    from .priority_engine import PriorityEngine
else:
    # Supports running this file directly from an IDE or Code Runner.
    from priority_engine import PriorityEngine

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

            if obj.lower() not in caption_lower:
                missing.append(obj)

        if len(missing) > 0:

            description += "\n\nDetected nearby objects: "

            description += ", ".join(missing)

            description += "."

        return description
