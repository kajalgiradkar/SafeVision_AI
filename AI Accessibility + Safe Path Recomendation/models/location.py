class Location:

    def __init__(self, latitude, longitude, address="Unknown"):

        self.latitude = latitude
        self.longitude = longitude
        self.address = address

    def display(self):

        print("\n========== Current Location ==========")
        print(f"Place      : {self.address}")
        print(f"Latitude   : {self.latitude}")
        print(f"Longitude  : {self.longitude}")
        print("======================================")