from speech.speech_input import SpeechInput
from location.location_service import LocationService


def main():

    print("===== AI Navigation Assistant =====\n")

    voice = SpeechInput()

    destination = voice.listen()

    if destination is None:
        return

    location_service = LocationService()

    latitude, longitude = location_service.get_location()

    print("\nCurrent Location")
    if latitude is None or longitude is None:
        print("Location not available (no GPS). Attempted public-IP lookup may have failed.")
    else:
        print(latitude)
        print(longitude)

    print("\nDestination")
    print(destination)


if __name__ == "__main__":
    main()