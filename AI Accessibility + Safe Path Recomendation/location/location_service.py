from models.location import Location


class LocationService:

    def __init__(self):

        self.location = None

    def update_location(self, latitude, longitude, address="Unknown"):

        self.location = Location(
            latitude,
            longitude,
            address
        )

    def get_location(self):

        return self.location