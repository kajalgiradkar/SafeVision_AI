import os
import logging
from pathlib import Path

logger = logging.getLogger("safevision.navigation.config")

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

# Load .env from the repository root if python-dotenv is installed.
ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT_DIR / ".env"
if load_dotenv and ENV_FILE.exists():
    load_dotenv(dotenv_path=ENV_FILE)

GOOGLE_MAPS_DIRECTIONS_API_KEY = os.getenv("GOOGLE_MAPS_DIRECTIONS_API_KEY", os.getenv("GOOGLE_MAPS_API_KEY", ""))
if not GOOGLE_MAPS_DIRECTIONS_API_KEY:
    logger.warning("GOOGLE_MAPS_DIRECTIONS_API_KEY is not set. Google Directions queries will use mock / fallback mode.")

GOOGLE_MAPS_GEOCODING_API_KEY = os.getenv("GOOGLE_MAPS_GEOCODING_API_KEY", os.getenv("GOOGLE_MAPS_API_KEY", ""))
if not GOOGLE_MAPS_GEOCODING_API_KEY:
    logger.warning("GOOGLE_MAPS_GEOCODING_API_KEY is not set. Reverse geocoding will use OpenStreetMap Nominatim.")

DIRECTIONS_URL = "https://maps.googleapis.com/maps/api/directions/json"