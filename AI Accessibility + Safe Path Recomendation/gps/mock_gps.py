from gps.gps_provider import GPSProvider


class MockGPS(GPSProvider):

    def get_coordinates(self):

        return (
            21.1458,
            79.0882
        )