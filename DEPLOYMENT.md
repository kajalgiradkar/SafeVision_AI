# SafeVision AI — Deployment & Operations Guide

This guide provides complete instructions for setting up, configuring, running, and deploying SafeVision AI on Windows, Linux, or macOS systems.

---

## 💻 System Prerequisites

- **Operating System**: Windows 10/11, Ubuntu 20.04+, or macOS 12+
- **Python**: Python 3.10 to 3.13
- **Audio Output**: Working speaker or headphone system (for TTS speech guidance)
- **Audio Input** *(Optional)*: Working microphone for voice command input
- **Network**: Internet access for Google Directions API and Geocoding API

---

## 🛠️ Step-by-Step Installation

### Step 1: Clone Repository
```powershell
git clone https://github.com/kajalgiradkar/SafeVision_AI.git
cd SafeVisionAI
```

### Step 2: Set Up Python Virtual Environment
```powershell
# Windows PowerShell
python -m venv venv
.\venv\Scripts\Activate.ps1

# Linux / macOS
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Required Dependencies
```powershell
pip install --upgrade pip
pip install -r requirements.txt
```

---

## ⚙️ Environment Configuration

1. Copy the example configuration file:
   ```powershell
   cp .env.example .env
   ```

2. Edit `.env` to supply your API credentials:
   ```env
   GOOGLE_MAPS_DIRECTIONS_API_KEY=AIzaSy...your_real_key_here
   GOOGLE_MAPS_GEOCODING_API_KEY=AIzaSy...your_real_key_here
   ```

> [!NOTE]
> Ensure the **Directions API** and **Geocoding API** are enabled on your Google Cloud Console project.

---

## 🚀 Running SafeVision AI

### Option A: Interactive Assistant CLI (Voice & Terminal UI)
To run the multimodal assistant in interactive terminal mode:
```powershell
python assistant_cli.py
```
**Features in CLI:**
- Automatic hardware check and location provider detection.
- Continuous voice input listening with fallback to terminal typing.
- Live turn-by-turn status reporting and audio playback.
- Emergency SOS triggering and voice confirmation.

### Option B: FastAPI Backend Server
To run the REST backend service:
```powershell
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
- **API Root**: `http://127.0.0.1:8000/`
- **Swagger Documentation**: `http://127.0.0.1:8000/docs`
- **ReDoc UI**: `http://127.0.0.1:8000/redoc`

---

## 🔧 Production Service Deployment (Windows & Linux)

### Windows Background Service (via NSSM or Task Scheduler)
1. Download [NSSM (Non-Sucking Service Manager)](https://nssm.cc/).
2. Run in Administrator PowerShell:
   ```powershell
   nssm install SafeVisionAPI "C:\Users\Kajal\Desktop\SafeVisionAI\venv\Scripts\uvicorn.exe" "backend.app.main:app --host 0.0.0.0 --port 8000"
   nssm set SafeVisionAPI AppDirectory "C:\Users\Kajal\Desktop\SafeVisionAI"
   nssm start SafeVisionAPI
   ```

### Linux Systemd Service (`/etc/systemd/system/safevision.service`)
```ini
[Unit]
Description=SafeVision AI REST Backend
After=network.target

[Service]
User=safevision
WorkingDirectory=/opt/safevision/SafeVisionAI
ExecStart=/opt/safevision/SafeVisionAI/venv/bin/uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=5
EnvironmentFile=/opt/safevision/SafeVisionAI/.env

[Install]
WantedBy=multi-user.target
```

---

## 🧪 Verification & Health Checks

Verify backend health:
```powershell
curl http://127.0.0.1:8000/api/health
# Expected: {"status": "ok"}
```

Run test suite:
```powershell
python -m unittest discover -s tests -v
# Expected: Ran 151 tests ... OK
```

---

## 🚨 Troubleshooting & FAQ

| Problem | Cause | Solution |
| :--- | :--- | :--- |
| `Directions API returned ZERO_RESULTS` | Origin/destination not routeable or invalid query | Verify network and ensure destinations are recognizable landmarks. |
| `GPS unavailable; falling back to IP Geolocation` | No physical GNSS serial device connected | Expected on desktop PCs. The system will use network coordinates automatically. |
| Speech recognition timeout | No microphone input detected | The CLI will automatically prompt for manual keyboard input. |
| `COMError / CoInitialize` on Windows | Multi-threaded Windows SAPI audio init | SafeVision's `VoiceOutputManager` handles Windows COM threading safely in background speech loops. |
