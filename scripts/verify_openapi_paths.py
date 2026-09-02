# scripts/verify_openapi_paths.py
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.app.main import app

schema = app.openapi()
paths = sorted(schema.get("paths", {}).keys())

print("=" * 75)
print("OPENAPI REGISTERED PATHS:")
print("=" * 75)
for p in paths:
    methods = list(schema["paths"][p].keys())
    print(f"[{', '.join(methods):^10}] {p}")
print("=" * 75)

required_paths = [
    "/api/v1/health",
    "/api/v1/location/reverse-geocode",
    "/api/v1/scene/analyze",
    "/api/v1/currency/recognize",
    "/api/v1/text/read",
    "/api/v1/text/read-numbers",
    "/api/v1/navigation/routes",
    "/api/v1/emergency/activate",
    "/api/v1/emergency/confirm",
    "/api/v1/emergency/cancel",
    "/api/v1/emergency/status",
]

missing = [p for p in required_paths if p not in paths]
if missing:
    print(f"❌ MISSING REQUIRED OPENAPI PATHS: {missing}")
    sys.exit(1)
else:
    print("✅ ALL REQUIRED ANDROID ENDPOINTS ARE REGISTERED IN OPENAPI!")
