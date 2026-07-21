class DirectionDetector:

    def __init__(self):
        pass

    def get_direction(self, x_center, frame_width):

        left_limit = frame_width / 3

        right_limit = 2 * frame_width / 3

        if x_center < left_limit:

            return "left"

        elif x_center > right_limit:

            return "right"

        else:

            return "ahead"