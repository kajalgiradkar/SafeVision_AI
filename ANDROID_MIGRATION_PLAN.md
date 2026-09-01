# SafeVision AI — Android Productization & Migration Plan

This document establishes the official architectural migration from the SafeVision AI Python prototype/reference system to a native, accessibility-first Android smartphone application.

---

## 1. Executive Architecture Overview

```
                      +------------------------------------------+
                      |          SafeVision AI (Android)         |
                      |        Native Kotlin + Jetpack Compose   |
                      +------------------------------------------+
                                     |          |
          +--------------------------+          +--------------------------+
          |                                                                |
[On-Device Hardware & Services]                                 [FastAPI Backend Services]
  - CameraX (Live Visual Feed)                                    - Multi-Route Generation (Google Directions)
  - FusedLocationProvider (GPS / LatLng)                         - Pedestrian Accessibility Scoring (0-100)
  - Android SpeechRecognizer (Multilingual STT)                   - Safest Route Ranking
  - Android TextToSpeech (Audio Guidance)                         - Server-Side Emergency Distribution & Log
  - Local Navigation State Machine (Arrival, Turn-Now)            - Heavy Multimodal Scene Inference (BLIP/MiDaS)
  - Voice Command Parser & Debounce Manager
```

---

## 2. On-Device vs. Backend Division of Responsibilities

| Subsystem | Execution Location | Rationale |
| :--- | :---: | :--- |
| **User Interface (UI)** | **Android (On-Device)** | High-contrast, large touch-target Compose screens designed for blind and low-vision accessibility. |
| **GPS & Real-Time Tracking** | **Android (On-Device)** | Accesses real smartphone GNSS hardware via `FusedLocationProviderClient` for accurate outdoor positioning. |
| **Turn-by-Turn Geometry Math** | **Android (On-Device)** | Calculates distance to upcoming step, cross-track error, 30m approach warnings, and 10m immediate turn triggers in real-time. |
| **Speech-to-Text (STT)** | **Android (On-Device)** | Native `SpeechRecognizer` provides low-latency multilingual voice recognition for English, Hindi, and Marathi. |
| **Text-to-Speech (TTS)** | **Android (On-Device)** | Native `TextToSpeech` engine provides natural, offline-capable, responsive speech playback without network lag. |
| **Camera Capture** | **Android (On-Device)** | `CameraX` captures optimized camera frames for real-time obstacle analysis. |
| **Accessibility Scoring** | **Backend (Server)** | Preserves validated algorithmic scoring (footways, road type, surface, pedestrian crossing safety) over Google Directions API. |
| **Multi-Route Generation** | **Backend (Server)** | Fetches candidate routes and polyline steps using Google Maps Directions API. |
| **Emergency Central Dispatch** | **Backend (Server)** | Records emergency events with verified GPS telemetry, notifies preconfigured contacts, and tracks dispatch status. |
| **Heavy Scene Captioning** | **Backend / Edge Model** | BLIP & MiDaS deep neural networks execute server-side (or on edge API) and return concise structured descriptions. |

---

## 3. Data Flow Architecture

### A. Safe Path Navigation Lifecycle
```
User Voice / Text: "मुझे नागपुर रेलवे स्टेशन लेकर चलो"
  ↓
Android SpeechRecognizer / CommandParser
  ↓ (Extracts destination: "नागपुर रेलवे स्टेशन")
Android HTTP POST /api/v1/navigation/routes { origin: [lat, lng], destination: "Nagpur..." }
  ↓
Backend: DirectionsService + AccessibilityScorer (Scores routes: e.g. 55/100, 75/100, 50/100)
  ↓
Android receives ranked routes, chooses highest safety score (75/100), loads steps & polyline
  ↓
Android FusedLocationProviderClient continuously samples GPS coordinates (1-2s intervals)
  ↓
Android TurnByTurnNavigator:
  - Dispatches initial guidance: "Head east on Aurangapura Rd"
  - Emits 30m approach warnings: "In 30 meters, turn right onto Wardha Road"
  - Emits 10m turn-now alerts: "Turn right now onto Wardha Road"
  - Emits arrival notification: "You have arrived at your destination"
```

### B. Two-Stage Emergency SOS Lifecycle
```
User triggers SOS (Voice "Emergency" / "मदद करो" / UI Button)
  ↓
Android transitions state to CONFIRMATION_REQUIRED
  ↓
TTS prompts: "Emergency alert will be sent. Say confirm to continue or cancel to stop."
  ↓
User says "Confirm" / "पुष्टि करो"
  ↓
Android retrieves high-accuracy GPS fix from FusedLocationProviderClient
  ↓
POST /api/v1/emergency/confirm { location: { lat, lng, address }, mode: "MOCK_ALERT" }
  ↓
TTS announces: "Emergency alert activated. Your location has been sent to your emergency contacts."
```

---

## 4. Required Android Permissions

```xml
<!-- Camera access for Scene Understanding -->
<uses-permission android:name="android.permission.CAMERA" />

<!-- Audio recording for voice commands -->
<uses-permission android:name="android.permission.RECORD_AUDIO" />

<!-- Real GNSS location for navigation & emergency -->
<uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" />
<uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION" />

<!-- Network access for backend REST APIs -->
<uses-permission android:name="android.permission.INTERNET" />
<uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />
```

---

## 5. Offline vs. Online Behavior & Failure Handling

| Failure Scenario | Fallback Behavior | User Announcement |
| :--- | :--- | :--- |
| **Backend Unreachable** | Offline voice commands & local status checks remain operational. Navigation shows retry state. | *"Navigation service unavailable. Please check your internet connection."* |
| **GPS Signal Lost / Weak** | Retains last known coordinate; prompts user that GPS precision is degraded. | *"GPS signal weak. Searching for satellite fix."* |
| **Microphone Unavailable** | Falls back to high-contrast large touch controls and on-screen keyboard. | Displays visual alert; prompts user to tap. |
| **Scene Vision API Offline** | Camera preview remains active; logs network error. | *"Scene description unavailable."* |
| **Emergency Network Failure** | Retains local emergency coordinates on screen; displays local emergency dialer. | *"Emergency alert could not be sent to server. Please dial local emergency services directly."* |

---

## 6. Technical Stack & Dependencies

- **Language**: Kotlin 2.x
- **UI Toolkit**: Jetpack Compose + Material 3 (High-Contrast Theme)
- **Location**: Google Play Services Location (`FusedLocationProviderClient`)
- **Camera**: AndroidX CameraX (`camera-core`, `camera-camera2`, `camera-lifecycle`, `camera-view`)
- **Networking**: Retrofit 2 + OkHttp 3 + Kotlinx Serialization
- **Architecture**: MVVM + Repository Pattern + StateFlow + Kotlin Coroutines
