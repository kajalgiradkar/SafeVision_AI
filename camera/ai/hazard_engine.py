class HazardEngine:

    HAZARDS = {

        "car",

        "bus",

        "truck",

        "motorcycle",

        "dog",

        "stairs"

    }

    def is_hazard(self, obj):

        return obj in self.HAZARDS