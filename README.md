# SafeVision AI — Assistive Multimodal Navigation & Safety Assistant

SafeVision AI is an intelligent, multimodal assistive platform built to empower visually impaired and low-vision individuals with real-time **Scene Understanding**, **Safe Path Navigation + Accessibility Scoring**, and **Two-Stage Emergency SOS**.

The system is delivered across two synchronized components:
1. **Android Smartphone Application (`android/`)**: Production-grade Kotlin / Jetpack Compose application leveraging CameraX, real phone GPS via `FusedLocationProviderClient`, on-device multilingual Speech-to-Text & Text-to-Speech (English, Hindi, Marathi), and accessible high-contrast UI.
2. **Python REST Backend & Reference Engine (`backend/`, `AI Accessibility + Safe Path Recomendation/`)**: FastAPI microservice with 151/151 tests verified passing, Google Directions integration, accessibility scoring, scene perception, and emergency coordination.

---

## 🌟 3 Primary Application Features

```
+-----------------------------------------------------------------------------------+
|                                SAFEVISION AI                                      |
+--------------------------+------------------------------+-------------------------+
|   1. SCENE UNDERSTANDING | 2. SAFE PATH NAVIGATION &    |  3. TWO-STAGE EMERGENCY |
|                          |    ACCESSIBILITY SCORING     |      SOS WORKFLOW       |
+--------------------------+------------------------------+-------------------------+
| • CameraX frame capture  | • Real phone GNSS via        | • Prominent SOS button  |
| • Object / obstacle      |   FusedLocationProvider      | • Voice activation:     |
|   detection & hazards    | • Candidate routes scoring   |   "Emergency" / "मदद"   |
| • Directional alerts     |   (e.g., 55/100, 75/100)     | • 2-stage confirmation  |
|   (center, left, right)  | • Safest path auto-selection |   ("Confirm" / "पुष्टि")|
| • Debounced TTS audio    | • 30m approach warnings      | • Real GPS fix dispatch |
|   announcements          | • 10m "Turn Now" triggers    | • Disclosed MOCK_ALERT  |
|                          | • <=15m arrival detection    |   safety dispatch mode  |
+--------------------------+------------------------------+-------------------------+
```

---

## 📱 Android Application (`android/`)

### Key Architecture & Technologies
- **UI Framework**: Jetpack Compose (Material 3 Dark Theme, 20:1 high-contrast, large touch targets >= 70dp).
- **Vision Perception**: AndroidX CameraX (`ImageCapture`, `PreviewView`).
- **GNSS Location**: Google Play Services `FusedLocationProviderClient` with `PRIORITY_HIGH_ACCURACY`. Discloses `REAL_GPS` vs `APPROXIMATE_NETWORK`.
- **Speech Engine**: Native Android `TextToSpeech` & `SpeechRecognizer` with seamless switching between English (`en-IN`), Hindi (`hi-IN`), and Marathi (`mr-IN`).
- **Networking**: Retrofit 2 + OkHttp + Gson for communicating with SafeVision FastAPI backend.
- **Pattern**: Clean Architecture MVVM (`MainViewModel`, `SafeVisionUiState`, StateFlows).

### Building the Android App
```powershell
cd android

# Run unit tests
.\gradlew.bat test

# Build Debug APK
.\gradlew.bat assembleDebug

# Output APK path:
# android/app/build/outputs/apk/debug/app-debug.apk
```

### Running on Physical Device / Emulator
1. Enable USB Debugging on your Android device (`Settings > Developer Options > USB Debugging`).
2. Connect device via USB or start an Android Emulator.
3. Install the APK:
```powershell
adb install -r android/app/build/outputs/apk/debug/app-debug.apk
```
4. Start backend server:
```powershell
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```
*(On emulator, the app automatically communicates with backend at `http://10.0.2.2:8000/api/v1/`).*

---

## 🏗️ Repository Structure

```
SafeVisionAI/
├── android/                                       # Native Android Application (Kotlin + Jetpack Compose)
│   ├── app/src/main/
│   │   ├── AndroidManifest.xml                    # Permissions (Camera, Mic, GPS, Internet)
│   │   └── java/com/safevision/ai/
│   │       ├── MainActivity.kt                    # Permissions request & Screen router
│   │       ├── data/
│   │       │   ├── model/Models.kt                # Route, Step, Hazard, Emergency models
│   │       │   ├── api/SafeVisionApi.kt           # Retrofit REST Client & Service
│   │       │   └── repository/Repositories.kt     # Navigation, Emergency, Scene repositories
│   │       ├── domain/
│   │       │   ├── location/LocationTracker.kt    # FusedLocationProviderClient manager
│   │       │   ├── navigation/TurnByTurnNavigator.kt # Haversine math & turn triggers
│   │       │   └── voice/                         # VoiceManager & Multilingual Command Parser
│   │       └── ui/
│   │           ├── screens/                       # MainScreen, NavigationScreen, EmergencyScreen, CameraScreen
│   │           ├── theme/                         # Accessible High-Contrast Theme
│   │           └── viewmodel/MainViewModel.kt     # StateFlow ViewModel
│   └── app/src/test/java/com/safevision/ai/       # Android JUnit Test Suite
│
├── backend/                                       # FastAPI Service
│   └── app/
│       ├── main.py                                # API Entrypoint
│       ├── schemas/                               # Pydantic Schemas (Navigation, Emergency, Scene)
│       └── api/v1/endpoints/                      # REST Endpoints (health, language, emergency, navigation, scene)
│
├── AI Accessibility + Safe Path Recomendation/   # Python Core Algorithms & Math Reference
│   ├── location/                                  # GPS & Geolocation Providers
│   ├── navigation/                                # Turn-by-Turn Engine & Simulator
│   ├── routes/                                    # Google Directions API Client
│   └── scoring/                                   # Route Accessibility Scoring Engine
│
├── emergency/                                     # Emergency State Machine
├── multilingual/                                  # Multilingual Speech & Localization
├── voice/                                         # Assistant Orchestration & CLI
├── tests/                                         # Python Automated Test Suite (151/151 passing)
│
├── ANDROID_MIGRATION_PLAN.md                      # Migration Blueprint & Division of Responsibilities
├── ANDROID_API.md                                 # REST API Contract Specification
├── ANDROID_DEVICE_TEST_CHECKLIST.md               # 15-Point Physical Device Verification Checklist
├── DEPLOYMENT_CHECKLIST.md                        # Production Audit & Hardening Matrix
└── assistant_cli.py                               # Interactive Reference CLI
```

---

## 🧪 Testing & Verification

### Android Unit Tests
```powershell
cd android
.\gradlew.bat test
```
- `VoiceCommandParserTest`: Verifies English, Hindi, and Marathi navigation, emergency, confirmation, cancel, and stop commands.
- `TurnByTurnNavigatorTest`: Verifies Haversine calculations, 30m approach alerts, 10m immediate turn alerts, and arrival detection.
- `EmergencyWorkflowTest`: Verifies 2-stage state machine transitions and telemetry payload integrity.

### Python Backend Tests
```powershell
python -m unittest discover -s tests -v
# 151/151 Tests Passing
```

---

## 🔒 Safety & Permissions
- **Real Phone GPS**: Requires `ACCESS_FINE_LOCATION`. Always discloses whether position fix is `REAL_GPS` or `APPROXIMATE_NETWORK`.
- **Emergency Safety Isolation**: Operates in disclosed `MOCK_ALERT` test mode by default to ensure safe validation without false 911/112 dispatches.
- **Audio Privacy**: Audio is processed exclusively on-device or via user-authorized speech recognition intents.

---

## 📄 License & Attribution
Developed for the SafeVision AI Assistive Navigation Initiative.
