from speech import tts
from speech.speech_input import SpeechInput
from speech.tts import TextToSpeech

from location.location_service import LocationService

from maps.directions_service import DirectionsService

from location.geocoder_service import GeocoderService
from gps.real_gps import RealGPS
from gps.mock_gps import MockGPS
from accessibility.accessibility_analyzer import AccessibilityAnalyzer
from accessibility.score_engine import AccessibilityScoreEngine
def main():

    tts = TextToSpeech()
    tts.speak("Welcome to the AI Navigation Assistant.")
    tts.speak("Please say your destination.")

    voice = SpeechInput()

    destination = voice.listen("Please say your destination.", max_attempts=3)
    if destination is None:
        tts.speak("I did not understand your destination after several attempts. Exiting.")
        return

    tts.speak(f"You said {destination}.")

    geocoder = GeocoderService()
    dest_lat, dest_lng, dest_address = geocoder.get_coordinates(destination)

    retry = 0
    while (dest_lat is None or dest_lng is None) and retry < 1:
        retry += 1
        tts.speak("Destination not found. Please say your destination again.")
        destination = voice.listen("Please say your destination again.", max_attempts=3)
        if destination is None:
            break
        tts.speak(f"You said {destination}.")
        dest_lat, dest_lng, dest_address = geocoder.get_coordinates(destination)

    if dest_lat is None or dest_lng is None:
        tts.speak("Destination not found. Please try again later.")
        return

    tts.speak(f"Destination recognized as {dest_address}.")
    destination = dest_address
    destination_coords = f"{dest_lat},{dest_lng}"

    location = LocationService()

    gps = RealGPS()
    latitude, longitude = gps.get_coordinates()

    if latitude is None or longitude is None:
        tts.speak("Unable to determine current location. Falling back to mock coordinates.")
        gps = MockGPS()
        latitude, longitude = gps.get_coordinates()
        if latitude is None or longitude is None:
            tts.speak("Unable to determine current location.")
            return
        tts.speak("Using fallback mock location.")

    location.update_location(latitude, longitude)

    tts.speak(f"Your current coordinates are {latitude} and {longitude}.")
    tts.speak("Searching routes now.")
    geocoder = GeocoderService()

    address = geocoder.get_address(
        latitude,
        longitude
    )
    tts.speak(f"Your current location is {address}.")

    tts.speak(f"Current location is {address}. Latitude {latitude}, longitude {longitude}.")
    tts.speak("Is this current location correct? Please answer yes or no.")
    current_ok = voice.listen("Please say yes or no.", max_attempts=3)
    if current_ok is None:
        tts.speak("I did not hear your answer. Using detected current location.")
        current_ok = "yes"

    current_ok = current_ok.strip().lower()
    if current_ok not in ("yes", "y", "yeah", "yup", "correct"):
        tts.speak("Please say your current location now.")
        corrected = voice.listen("Please say your current location.", max_attempts=3)
        if corrected:
            corrected_lat, corrected_lng, corrected_addr = geocoder.get_coordinates(corrected)
            if corrected_lat is not None and corrected_lng is not None:
                latitude, longitude, address = corrected_lat, corrected_lng, corrected_addr
                tts.speak(f"Using corrected current location: {address}.")
            else:
                tts.speak("Could not resolve the manual current location. Using detected location.")
        else:
            tts.speak("I did not understand the current location. Using detected location.")

    directions = DirectionsService()

    routes = directions.get_routes(
        latitude,
        longitude,
        destination_coords
    )

    if len(routes) == 0:
        tts.speak("No route found. Showing fallback accessibility score.")
        engine = AccessibilityScoreEngine()
        fallback_data = engine.get_default_accessibility_data()
        fallback_score = engine.calculate(fallback_data)
        fallback_summary = engine.format_score_summary(fallback_data)
        print()
        print(fallback_summary)
        print("Accessibility Score :", fallback_score)
        tts.speak(fallback_summary)
        return

    analyzer = AccessibilityAnalyzer()
    engine = AccessibilityScoreEngine()

    for index, route in enumerate(routes, start=1):
        accessibility_data = analyzer.analyze(route)
        score = engine.calculate(accessibility_data)
        score_summary = engine.format_score_summary(accessibility_data)

        print("\n==========================")
        print(f"Route {index}")
        route.display()
        print(f"Accessibility Score : {score}/100")
        print("==========================")

        tts.speak(score_summary)

    tts.speak(f"Found {len(routes)} routes. Here are the available routes.")

    for index, route in enumerate(routes, start=1):
        route_text = f"Route {index}: {route.summary}, distance {route.distance_text}, duration {route.duration_text}."
        tts.speak(route_text)


if __name__ == "__main__":
    main()