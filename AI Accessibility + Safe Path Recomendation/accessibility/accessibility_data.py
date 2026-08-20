class AccessibilityData:

    def __init__(
        self,
        footpath=False,
        crossing="none",
        crowd="low",
        construction=False,
        drain=False,
        traffic="low"
    ):

        self.footpath = bool(footpath)
        self.crossing = str(crossing).lower()
        self.crowd = str(crowd).lower()
        self.construction = bool(construction)
        self.drain = bool(drain)
        self.traffic = str(traffic).lower()

    def to_dict(self):
        return {
            "footpath": self.footpath,
            "crossing": self.crossing,
            "crowd": self.crowd,
            "construction": self.construction,
            "drain": self.drain,
            "traffic": self.traffic
        }

    def get(self, key, default=None):
        return self.to_dict().get(key, default)

    def __getitem__(self, key):
        return self.to_dict()[key]

    @classmethod
    def from_dict(cls, data):
        if not data or not isinstance(data, dict):
            return cls()
        return cls(
            footpath=data.get("footpath", False),
            crossing=data.get("crossing", "none"),
            crowd=data.get("crowd", "low"),
            construction=data.get("construction", False),
            drain=data.get("drain", False),
            traffic=data.get("traffic", "low")
        )