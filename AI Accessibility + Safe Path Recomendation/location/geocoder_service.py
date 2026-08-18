import requests

from config import GOOGLE_MAPS_GEOCODING_API_KEY


class GeocoderService:

    def get_address(self, latitude, longitude):

        url = "https://maps.googleapis.com/maps/api/geocode/json"

        params = {
            "latlng": f"{latitude},{longitude}",
            "key": GOOGLE_MAPS_GEOCODING_API_KEY
        }

        response = requests.get(url, params=params)

        data = response.json()

        if data["status"] == "OK":

            return data["results"][0]["formatted_address"]

        return "Unknown Location"

    def get_coordinates(self, address):

        url = "https://maps.googleapis.com/maps/api/geocode/json"

        params = {
            "address": address,
            "key": GOOGLE_MAPS_GEOCODING_API_KEY
        }

        response = requests.get(url, params=params)

        data = response.json()

        if data["status"] != "OK" or len(data.get("results", [])) == 0:

            return None, None, None

        result = data["results"][0]
        location = result["geometry"]["location"]
        formatted_address = result.get("formatted_address", address)

        return float(location["lat"]), float(location["lng"]), formatted_address
