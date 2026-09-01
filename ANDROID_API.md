# SafeVision AI — Android REST API Specification

This document details the backend REST API contract consumed by the native Android application (`com.safevision.ai`).

Base URL (Development / Local Wi-Fi): `http://<HOST_IP>:8000/api/v1`

---

## 1. System Health & Diagnostics

### `GET /api/health`
Checks backend service availability and model initialization status.
- **Response `200 OK`**:
```json
{
  "status": "ok"
}
```

---

## 2. Navigation & Safe Path Recommendation

### `POST /api/v1/navigation/routes` (Alias: `/api/v1/navigation/search`)
Computes candidate pedestrian walking routes via Google Maps Directions API, scores each route for accessibility and road safety (footways, crossings, surface quality), and returns a ranked list with turn-by-turn steps.

- **Request Body**:
```json
{
  "origin": {
    "latitude": 21.1458,
    "longitude": 79.0882
  },
  "destination": "Nagpur Railway Station",
  "mode": "walking",
  "language": "en-IN"
}
```

- **Response `200 OK`**:
```json
{
  "origin_address": "Sitabuldi, Nagpur, Maharashtra 440001, India",
  "destination_address": "Nagpur Junction railway station, Sitabuldi, Nagpur, Maharashtra 440001, India",
  "routes_count": 2,
  "recommended_route_index": 0,
  "routes": [
    {
      "route_index": 0,
      "summary": "via Central Ave / Station Rd",
      "distance_meters": 1250,
      "duration_seconds": 960,
      "distance_text": "1.3 km",
      "duration_text": "16 mins",
      "accessibility_score": 75.0,
      "accessibility_rating": "Good Accessible Walkway",
      "is_recommended": true,
      "overview_polyline": "u{~nCmb|tL...",
      "steps": [
        {
          "step_index": 0,
          "instruction": "Head east on Station Rd toward Central Ave",
          "distance_meters": 150,
          "duration_seconds": 120,
          "start_location": { "latitude": 21.1458, "longitude": 79.0882 },
          "end_location": { "latitude": 21.1462, "longitude": 79.0895 },
          "maneuver": "turn-straight"
        }
      ]
    }
  ]
}
```

### `GET /api/v1/navigation/status`
Retrieves current navigation session status.
- **Response `200 OK`**:
```json
{
  "is_active": true,
  "current_destination": "Nagpur Railway Station",
  "active_route_index": 0,
  "guidance_state": "NAVIGATING"
}
```

### `POST /api/v1/navigation/reset` (Alias: `/api/v1/navigation/stop`)
Clears active route session in backend.
- **Response `200 OK`**:
```json
{
  "status": "reset",
  "message": "Navigation state cleared."
}
```

---

## 3. Two-Stage Emergency SOS

### `GET /api/v1/emergency/status`
Queries current emergency state.
- **Response `200 OK`**:
```json
{
  "status": "idle"
}
```

### `POST /api/v1/emergency/activate`
Initiates emergency workflow. Moves state to `confirmation_required` without sending external alerts.
- **Response `200 OK`**:
```json
{
  "status": "confirmation_required",
  "requires_confirmation": true,
  "message": "Emergency activated. Confirmation required before dispatch."
}
```

### `POST /api/v1/emergency/confirm`
Confirms the pending emergency and dispatches SOS payload to registered contacts (in `MOCK_ALERT` test mode).
- **Request Body (Optional Location Telemetry)**:
```json
{
  "latitude": 21.1458,
  "longitude": 79.0882,
  "address": "Sitabuldi, Nagpur, Maharashtra"
}
```
- **Response `200 OK`**:
```json
{
  "status": "activated",
  "message": "Emergency confirmed. Alert dispatched to contacts.",
  "event": {
    "timestamp": "2026-08-21T11:20:00Z",
    "location": "Sitabuldi, Nagpur (21.1458, 79.0882)",
    "mode": "MOCK_ALERT"
  }
}
```

### `POST /api/v1/emergency/cancel`
Cancels a pending or active emergency alert.
- **Response `200 OK`**:
```json
{
  "status": "cancelled",
  "message": "Emergency alert cancelled."
}
```

---

## 4. Scene Understanding

### `POST /api/v1/scene/analyze` (Alias: `/api/v1/scene/describe`)
Accepts a JPEG/PNG camera frame, executes YOLOv8 object detection + MiDaS depth estimation + BLIP semantic captioning, and returns priority obstacles and structured scene description.

- **Request**: Multipart Form Data with image file (`file`)
- **Response `200 OK`**:
```json
{
  "scene_caption": "A sidewalk with a person walking ahead and a tree on the left side.",
  "safety_rating": "CAUTION",
  "priority_hazards": [
    {
      "object_class": "person",
      "distance_meters": 2.1,
      "direction": "CENTER",
      "hazard_level": "LOW",
      "voice_prompt": "Person ahead at 2 meters."
    }
  ],
  "concise_voice_announcement": "Person ahead at 2 meters."
}
```

---

## 5. Multilingual Settings

### `GET /api/v1/language`
- **Response `200 OK`**:
```json
{
  "current": "en-IN",
  "supported": ["en-IN", "hi-IN", "mr-IN"]
}
```

### `POST /api/v1/language/set`
- **Request Body**:
```json
{
  "language": "hi-IN"
}
```
- **Response `200 OK`**:
```json
{
  "status": "ok",
  "language": "hi-IN"
}
```
