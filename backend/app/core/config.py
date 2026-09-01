# backend/app/core/config.py
import os
from pathlib import Path
from typing import List

try:
    from dotenv import load_dotenv
    ROOT_DIR = Path(__file__).resolve().parents[3]
    ENV_FILE = ROOT_DIR / ".env"
    if ENV_FILE.exists():
        load_dotenv(dotenv_path=ENV_FILE)
except ImportError:
    pass


class Settings:
    PROJECT_NAME: str = os.getenv("PROJECT_NAME", "SafeVision AI")
    API_V1_STR: str = "/api/v1"
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "production")

    # API Keys
    GOOGLE_MAPS_DIRECTIONS_API_KEY: str = os.getenv("GOOGLE_MAPS_DIRECTIONS_API_KEY", "")
    GOOGLE_MAPS_GEOCODING_API_KEY: str = os.getenv("GOOGLE_MAPS_GEOCODING_API_KEY", "")
    GOOGLE_MAPS_API_KEY: str = os.getenv("GOOGLE_MAPS_API_KEY", os.getenv("GOOGLE_MAPS_GEOCODING_API_KEY", ""))
    HF_TOKEN: str = os.getenv("HF_TOKEN", "")

    # Network & Timeout Configuration
    EXTERNAL_API_TIMEOUT_SECONDS: float = float(os.getenv("EXTERNAL_API_TIMEOUT_SECONDS", "8.0"))
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # Configurable CORS origins
    ALLOWED_ORIGINS: List[str] = [
        origin.strip()
        for origin in os.getenv(
            "ALLOWED_ORIGINS",
            "*"
        ).split(",")
        if origin.strip()
    ]


settings = Settings()

