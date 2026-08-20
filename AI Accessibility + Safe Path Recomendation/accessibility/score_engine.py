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
        elif hasattr(data, "to_dict"):
            data = data.to_dict()

        score = 0

        # Footpath Available - 25%
        if data.get("footpath"):
            score += self.weights["footpath"]

        # Road Crossing Safety - 20%
        crossing = str(data.get("crossing", "")).lower()
        if crossing == "safe":
            score += 20
        elif crossing == "moderate":
            score += 10

        # Crowd Density - 15%
        crowd = str(data.get("crowd", "")).lower()
        if crowd == "low":
            score += 15
        elif crowd == "medium":
            score += 8

        # Construction Zones - 15% (score if no construction)
        if not data.get("construction"):
            score += 15

        # Open Drains / Potholes - 15% (score if no drain/pothole)
        if not data.get("drain"):
            score += 15

        # Traffic Level - 10%
        traffic = str(data.get("traffic", "")).lower()
        if traffic == "low":
            score += 10
        elif traffic == "medium":
            score += 5

        # Ensure score is clamped strictly between 0 and 100
        return max(0, min(100, score))

    def format_score_summary(self, data=None):
        score = self.calculate(data or self.get_default_accessibility_data())
        return f"Accessibility Score: {score}/100"
