class DistanceEstimator:

    def get_distance_label(self, depth):

        if depth > 0.75:
            return "very close"

        elif depth > 0.55:
            return "close"

        elif depth > 0.35:
            return "medium distance"

        else:
            return "far"