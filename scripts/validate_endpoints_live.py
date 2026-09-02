# scripts/validate_endpoints_live.py
"""
Live validation of all FastAPI endpoints, content negotiation,
CORS headers, and web portal access.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient
from backend.app.main import app

def run_validation():
    client = TestClient(app)
    results = []

    def check(name, condition, detail=""):
        status = "PASS" if condition else "FAIL"
        results.append((name, status, detail))
        print(f"[{status}] {name}: {detail}")

    # 1. Root content negotiation (JSON for API)
    r = client.get("/")
    check("GET / (JSON)", r.status_code == 200 and "portal" in r.json(), f"Status {r.status_code}, data={r.json().get('portal')}")

    # 2. Root content negotiation (HTML for browser)
    r = client.get("/", headers={"accept": "text/html,application/xhtml+xml"})
    check("GET / (HTML Portal)", r.status_code == 200 and "text/html" in r.headers.get("content-type", "") and "SafeVision AI" in r.text, f"Content-Type={r.headers.get('content-type')}")

    # 3. Direct /app portal
    r = client.get("/app")
    check("GET /app", r.status_code == 200 and "SafeVision AI" in r.text, f"Length={len(r.text)} bytes")

    # 4. Root health
    r = client.get("/health")
    check("GET /health", r.status_code == 200 and r.json().get("status") == "ok", f"Status {r.status_code}, response={r.json()}")

    # 5. Canonical API v1 health
    r = client.get("/api/v1/health")
    check("GET /api/v1/health", r.status_code == 200 and r.json().get("status") == "ok", f"Status {r.status_code}")

    # 6. Readiness probe
    r = client.get("/api/v1/ready")
    check("GET /api/v1/ready", r.status_code == 200 and "dependencies" in r.json(), f"Status {r.status_code}, status={r.json().get('status')}")

    # 7. Language settings
    r = client.get("/api/v1/language")
    check("GET /api/v1/language", r.status_code == 200 and "supported_languages" in r.json(), f"Active lang={r.json().get('current_language')}")

    # 8. Set language
    r = client.post("/api/v1/language/set", json={"language": "hi-IN"})
    check("POST /api/v1/language/set (hi-IN)", r.status_code == 200 and r.json().get("current_language") == "hi-IN", f"Switched to={r.json().get('current_language')}")

    # Restore language to English
    client.post("/api/v1/language/set", json={"language": "en-IN"})

    # 9. Reverse geocode
    r = client.get("/api/v1/location/reverse-geocode?latitude=21.1458&longitude=79.0882")
    check("GET /api/v1/location/reverse-geocode", r.status_code == 200 and ("address" in r.json() or "formatted_address" in r.json()), f"Address={r.json().get('address', '')[:40]}")

    # 10. Navigation routes search
    nav_payload = {
        "origin": {"latitude": 21.1458, "longitude": 79.0882},
        "destination": "Nagpur Railway Station",
        "mode": "walking",
        "language": "en-IN"
    }
    r = client.post("/api/v1/navigation/routes", json=nav_payload)
    check("POST /api/v1/navigation/routes", r.status_code == 200 and len(r.json().get("routes", [])) > 0, f"Routes count={len(r.json().get('routes', []))}")

    # 11. Navigation status
    r = client.get("/api/v1/navigation/status")
    check("GET /api/v1/navigation/status", r.status_code == 200, f"Nav status={r.json().get('is_active')}")

    # 12. Emergency SOS activation & cancellation
    r = client.post("/api/v1/emergency/activate", json={"source": "test", "require_confirmation": True})
    event_id = r.json().get("event_id") if r.status_code == 200 else None
    check("POST /api/v1/emergency/activate", r.status_code == 200 and event_id is not None, f"Event ID={event_id}")

    if event_id:
        r = client.get("/api/v1/emergency/status")
        check("GET /api/v1/emergency/status", r.status_code == 200 and r.json().get("status") in ("confirmation_required", "confirmed"), f"Status={r.json().get('status')}")

        r = client.post("/api/v1/emergency/cancel", json={"event_id": event_id, "reason": "Validation test complete"})
        check("POST /api/v1/emergency/cancel", r.status_code == 200 and r.json().get("status") == "cancelled", f"Status={r.json().get('status')}")

    # 13. Currency recognition endpoint
    import io
    from PIL import Image
    import numpy as np

    img_raw = np.full((150, 300, 3), (120, 120, 120), dtype=np.uint8)
    buf = io.BytesIO()
    Image.fromarray(img_raw).save(buf, format="JPEG")
    test_img_bytes = buf.getvalue()

    r = client.post("/api/v1/currency/recognize?lang=en", files={"file": ("curr.jpg", test_img_bytes, "image/jpeg")})
    check("POST /api/v1/currency/recognize", r.status_code == 200 and "denomination" in r.json(), f"Denom={r.json().get('denomination')}, conf={r.json().get('confidence')}")

    # 14. Text reader endpoint
    r = client.post("/api/v1/text/read?mode=full_text&lang=en", files={"file": ("text.jpg", test_img_bytes, "image/jpeg")})
    check("POST /api/v1/text/read", r.status_code == 200 and "text" in r.json(), f"Has text={r.json().get('has_text')}")

    # 15. Number reader endpoint
    r = client.post("/api/v1/text/read-numbers?lang=en", files={"file": ("nums.jpg", test_img_bytes, "image/jpeg")})
    check("POST /api/v1/text/read-numbers", r.status_code == 200 and "numbers" in r.json(), f"Total numbers={r.json().get('total_count')}")

    # 16. CORS headers
    r = client.options(
        "/api/v1/health",
        headers={
            "Origin": "https://myapp.example.com",
            "Access-Control-Request-Method": "GET"
        }
    )
    allow_origin = r.headers.get("access-control-allow-origin")
    check("CORS Origin Header", allow_origin is not None, f"Access-Control-Allow-Origin={allow_origin}")

    print("\n--- SUMMARY ---")
    all_pass = all(s == "PASS" for _, s, _ in results)
    print(f"Total endpoints validated: {len(results)}, All Passed: {all_pass}")
    return all_pass

if __name__ == "__main__":
    success = run_validation()
    sys.exit(0 if success else 1)
