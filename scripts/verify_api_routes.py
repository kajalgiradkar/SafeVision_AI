# scripts/verify_api_routes.py
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.app.main import app
from fastapi.testclient import TestClient
from fastapi.routing import APIRoute

print("=" * 75)
print("REGISTERED FASTAPI ROUTES:")
print("=" * 75)


def get_all_routes(routes, prefix=""):
    result = []
    for r in routes:
        if isinstance(r, APIRoute):
            methods_str = ", ".join(sorted(r.methods))
            result.append((methods_str, r.path))
        elif hasattr(r, "routes"):
            result.extend(get_all_routes(r.routes, prefix=getattr(r, "path", "")))
    return result


for methods_str, path in get_all_routes(app.routes):
    print(f"[{methods_str:^12}] -> {path}")
print("=" * 75)

# Verify key endpoints with TestClient
client = TestClient(app)

endpoints_to_test = [
    ("GET", "/api/v1/health"),
    ("GET", "/api/health"),
    ("GET", "/api/v1/location/reverse-geocode?latitude=21.1458&longitude=79.0882"),
    ("GET", "/api/location/reverse-geocode?latitude=21.1458&longitude=79.0882"),
    ("POST", "/api/v1/emergency/activate"),
    ("POST", "/api/v1/emergency/confirm"),
    ("POST", "/api/v1/emergency/cancel"),
    ("GET", "/api/v1/emergency/status"),
    ("POST", "/api/v1/currency/recognize"),
    ("POST", "/api/v1/text/read"),
    ("POST", "/api/v1/text/read-numbers"),
    ("GET", "/api/v1/openapi.json"),
    ("GET", "/"),
]

print("\nTESTING ENDPOINTS WITH HTTP TEST CLIENT:")
print("=" * 75)
all_ok = True
for method, url in endpoints_to_test:
    if method == "GET":
        resp = client.get(url)
    elif method == "POST":
        resp = client.post(url, json={})
    status = resp.status_code
    is_pass = status in (200, 422, 400) and status != 404
    status_icon = "✅ PASS" if is_pass else "❌ FAIL (404)"
    print(f"{status_icon} | [{method:^4}] {url:<55} | HTTP {status}")
    if not is_pass:
        all_ok = False

print("=" * 75)
if all_ok:
    print("ALL API ENDPOINTS PROPERLY REGISTERED AND REACHABLE! NO 404s.")
else:
    print("SOME ENDPOINTS RETURNED 404!")
    sys.exit(1)
