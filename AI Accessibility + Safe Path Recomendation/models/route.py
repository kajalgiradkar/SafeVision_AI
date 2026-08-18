class Route:

    def __init__(
        self,
        distance_text,
        distance_value,
        duration_text,
        duration_value,
        summary,
        polyline
    ):

        self.distance_text = distance_text
        self.distance_value = distance_value

        self.duration_text = duration_text
        self.duration_value = duration_value

        self.summary = summary
        self.polyline = polyline

    def display(self):

        print("---------------------------")
        print("Road      :", self.summary)
        print("Distance  :", self.distance_text)
        print("Duration  :", self.duration_text)
        print("---------------------------")