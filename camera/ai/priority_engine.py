class PriorityEngine:
    """Order detected objects by their relevance to a safety description."""

    # Put potentially safety-critical objects first while preserving the
    # detector's original order for objects with the same priority.
    _SAFETY_PRIORITY = {
        "person": 0,
        "car": 1,
        "bus": 1,
        "truck": 1,
        "motorcycle": 1,
        "bicycle": 2,
        "traffic light": 2,
        "stop sign": 2,
    }

    def prioritize(self, objects):
        return sorted(
            objects,
            key=lambda obj: self._SAFETY_PRIORITY.get(str(obj).lower(), 3),
        )
