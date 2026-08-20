from collections import Counter
from camera.ai.priority_engine import PriorityEngine

class SceneFusion:

    def __init__(self):
        self.priority = PriorityEngine()

    def fuse(self, caption, detected_objects):

        # Extract object names if dicts are passed, or use string directly
        raw_names = [
            obj["name"] if isinstance(obj, dict) else str(obj)
            for obj in (detected_objects or [])
        ]

        # Remove duplicate object names while preserving order
        unique_objects = list(dict.fromkeys(raw_names))
        objects = self.priority.prioritize(unique_objects)

        caption = (caption or "").strip()

        if caption == "":
            caption = "The surroundings could not be understood."

        description = caption

        missing = []
        caption_lower = caption.lower()

        # Add objects that BLIP didn't mention
        for object_name in objects:
            if object_name.lower() not in caption_lower:
                missing.append(object_name)

        if len(missing) > 0:
            description += "\n\nDetected nearby objects: "
            description += ", ".join(missing)
            description += "."

        return description