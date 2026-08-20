# backend/app/core/config.py
import os
from pathlib import Path
from pydantic import BaseModel

try:
    from dotenv import load_dotenv
    ROOT_DIR = Path(__file__).resolve().parents[3]
    ENV_FILE = ROOT_DIR / ".env"
    if ENV_FILE.exists():
        load_dotenv(dotenv_path=ENV_FILE)
except ImportError:
    pass


class Settings:
    PROJECT_NAME: str = "SafeVision AI"
    API_V1_STR: str = "/api"
    VERSION: str = "1.0.0"

    GOOGLE_MAPS_DIRECTIONS_API_KEY: str = os.getenv("GOOGLE_MAPS_DIRECTIONS_API_KEY", "")
    GOOGLE_MAPS_GEOCODING_API_KEY: str = os.getenv("GOOGLE_MAPS_GEOCODING_API_KEY", "")
    HF_TOKEN: str = os.getenv("HF_TOKEN", "")

    # Configurable CORS origins
    ALLOWED_ORIGINS: list[str] = [
        origin.strip()
        for origin in os.getenv(
            "ALLOWED_ORIGINS",
            "http://localhost:3000,http://localhost:5173,http://127.0.0.1:3000,http://127.0.0.1:5173,http://localhost:8000"
        ).split(",")
        if origin.strip()
    ]


settings = Settings()
