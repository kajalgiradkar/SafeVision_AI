import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

# Load .env from the repository root if python-dotenv is installed.
ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT_DIR / ".env"
if load_dotenv and ENV_FILE.exists():
    load_dotenv(dotenv_path=ENV_FILE)

GOOGLE_MAPS_DIRECTIONS_API_KEY = os.getenv("GOOGLE_MAPS_DIRECTIONS_API_KEY", "")
if not GOOGLE_MAPS_DIRECTIONS_API_KEY:
    raise ValueError("GOOGLE_MAPS_DIRECTIONS_API_KEY is not set. Add it to your environment or .env file.")

GOOGLE_MAPS_GEOCODING_API_KEY = os.getenv("GOOGLE_MAPS_GEOCODING_API_KEY", "")
if not GOOGLE_MAPS_GEOCODING_API_KEY:
    raise ValueError("GOOGLE_MAPS_GEOCODING_API_KEY is not set. Add it to your environment or .env file.")

DIRECTIONS_URL = "https://maps.googleapis.com/maps/api/directions/json"