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

    location_service = LocationService()
    current_loc = location_service.resolve_current_location()

    latitude = current_loc.latitude
    longitude = current_loc.longitude
    address = current_loc.address

    if latitude is None or longitude is None:
        tts.speak("Unable to determine current location.")
        return

    if current_loc.provider == "REAL_GPS":
        tts.speak(f"Your current GPS location is {address}.")
    elif current_loc.provider == "IP_GEOLOCATION":
        tts.speak(f"I could not access your GPS. Your approximate network location is {address}.")
    else:
        tts.speak(f"GPS is unavailable. Demo location is being used: {address}.")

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

    evaluated_routes = []

    for index, route in enumerate(routes, start=1):
        accessibility_data = analyzer.analyze(route)
        score = engine.calculate(accessibility_data)
        score_summary = engine.format_score_summary(accessibility_data)

        route.accessibility_data = accessibility_data
        route.accessibility_score = score

        evaluated_routes.append({
            "index": index,
            "route": route,
            "score": score,
            "data": accessibility_data
        })

        print("\n==========================")
        print(f"Route {index}: {route.summary}")
        route.display()
        print(f"Accessibility Score : {score}/100")
        print(f"Features: Footpath={accessibility_data.footpath}, Crossing={accessibility_data.crossing}, Traffic={accessibility_data.traffic}, Construction={accessibility_data.construction}")
        print("==========================")

    # Rank routes: Primary = highest Accessibility Score, Secondary = shortest duration/distance
    ranked_routes = sorted(
        evaluated_routes,
        key=lambda r: (r["score"], -r["route"].duration_value, -r["route"].distance_value),
        reverse=True
    )
    recommended = ranked_routes[0]

    print("\n" + "=" * 40)
    print("ROUTE COMPARISON & RECOMMENDATION")
    print("=" * 40)
    for r in ranked_routes:
        marker = " [RECOMMENDED SAFEST]" if r == recommended else ""
        print(f"Route {r['index']} ({r['route'].summary}): Distance={r['route'].distance_text}, Duration={r['route'].duration_text}, Accessibility Score={r['score']}/100{marker}")
    print("=" * 40 + "\n")

    tts.speak(f"Found {len(routes)} routes.")

    for item in evaluated_routes:
        route_text = (
            f"Route {item['index']} via {item['route'].summary}: "
            f"distance {item['route'].distance_text}, duration {item['route'].duration_text}, "
            f"accessibility score {item['score']} out of 100."
        )
        tts.speak(route_text)

    # Announce recommended safest route
    rec_text = (
        f"Recommendation: Route {recommended['index']} via {recommended['route'].summary} is the safest path "
        f"with an accessibility score of {recommended['score']} out of 100."
    )
    print(rec_text)
    tts.speak(rec_text)

    # Announce hazard warning if construction or open drain exists on recommended route
    rec_data = recommended["data"]
    if rec_data.construction:
        tts.speak("Caution: Construction zones reported along this path.")
    if rec_data.drain:
        tts.speak("Caution: Open drains or ditch hazards reported near this path.")


if __name__ == "__main__":
    main()