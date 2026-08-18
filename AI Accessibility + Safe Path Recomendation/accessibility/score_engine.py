class AccessibilityScoreEngine:

    def __init__(self):

        self.weights = {

            "footpath": 25,

            "crossing": 20,

            "crowd": 15,

            "construction": 15,

            "drain": 15,

            "traffic": 10

        }

    def get_default_accessibility_data(self):
        return {
            "footpath": True,
            "crossing": "safe",
            "crowd": "medium",
            "construction": False,
            "drain": False,
            "traffic": "low"
        }

    def calculate(self, data):
        if not data:
            data = self.get_default_accessibility_data()

        score = 0

        # Footpath
        if data.get("footpath"):

            score += self.weights["footpath"]

        # Crossing

        if data.get("crossing") == "safe":

            score += 20

        elif data.get("crossing") == "moderate":

            score += 10

        # Crowd

        if data.get("crowd") == "low":

            score += 15

        elif data.get("crowd") == "medium":

            score += 8

        # Construction

        if not data.get("construction"):

            score += 15

        # Drain

        if not data.get("drain"):

            score += 15

        # Traffic

        if data.get("traffic") == "low":

            score += 10

        elif data.get("traffic") == "medium":

            score += 5

        return score

    def format_score_summary(self, data=None):
        score = self.calculate(data or self.get_default_accessibility_data())
        return f"Accessibility Score: {score}/100"
