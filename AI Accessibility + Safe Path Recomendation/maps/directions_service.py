import requests

from config import GOOGLE_MAPS_DIRECTIONS_API_KEY
from config import DIRECTIONS_URL

from models.route import Route


class DirectionsService:

    def get_routes(
        self,
        latitude,
        longitude,
        destination
    ):

        origin = f"{latitude},{longitude}"

        params = {

            "origin": origin,

            "destination": destination,

            "alternatives": "true",

            "mode": "walking",

            "key": GOOGLE_MAPS_DIRECTIONS_API_KEY

        }

        if not GOOGLE_MAPS_DIRECTIONS_API_KEY:
            print("Google Maps Directions API key is missing or invalid.")
            print("Set GOOGLE_MAPS_DIRECTIONS_API_KEY in your environment or .env file.")
            return []

        response = requests.get(

            DIRECTIONS_URL,

            params=params

        )

        data = response.json()

        routes = []

        if data["status"] != "OK":

            print("Directions API Error:", data["status"])
            print("Error message:", data.get("error_message"))
            return routes

        for item in data["routes"]:

            leg = item["legs"][0]

            route = Route(

                distance_text=leg["distance"]["text"],

                distance_value=leg["distance"]["value"],

                duration_text=leg["duration"]["text"],

                duration_value=leg["duration"]["value"],

                summary=item.get("summary", "Unknown"),

                polyline=item["overview_polyline"]["points"]

            )

            routes.append(route)

        return routes