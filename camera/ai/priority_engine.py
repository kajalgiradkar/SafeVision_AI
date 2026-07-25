class PriorityEngine:

    IMPORTANT = {

        "person",

        "car",

        "bus",

        "truck",

        "motorcycle",

        "dog",

        "bicycle",

        "stairs",

        "chair",

        "door"

    }

    def prioritize(self, objects):

        high = []

        low = []

        for obj in objects:

            if obj in self.IMPORTANT:

                high.append(obj)

            else:

                low.append(obj)

        return high + low