# SafeVision AI — Physical Android Device Testing Checklist

This checklist provides a structured guide for validating the SafeVision AI APK on a physical Android smartphone.

---

## 📱 Device Setup & Preparation

- [ ] **Enable Developer Options**: Navigate to *Settings > About Phone > Tap 'Build Number' 7 times*.
- [ ] **Enable USB Debugging**: Under *Settings > Developer Options*, toggle on *USB Debugging*.
- [ ] **Connect Smartphone to PC**: Connect via USB cable and authorize computer on the phone prompt.
- [ ] **Verify Device Recognition**:
  ```powershell
  adb devices
  ```

---

## 🛠️ Build & Installation

1. **Build the Debug APK**:
   ```powershell
   cd android
   .\gradlew.bat assembleDebug
   ```
2. **Install APK to Device**:
   ```powershell
   adb install -r app/build/outputs/apk/debug/app-debug.apk
   ```

---

## ⚙️ Backend Connectivity Configuration

When testing locally over Wi-Fi:
- [ ] Ensure PC and phone are on the same Wi-Fi network.
- [ ] Find PC IP address: `ipconfig` (e.g. `192.168.1.50`).
- [ ] Start backend server on all interfaces:
  ```powershell
  uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
  ```
- [ ] Enter `http://192.168.1.50:8000/api/v1` in the SafeVision AI app settings or build configuration.

---

## 🧪 Device Feature Verification Matrix

### 1. Permissions & Hardware Initialization
- [ ] **Camera Permission**: App prompts for Camera permission on first camera activation.
- [ ] **Microphone Permission**: App prompts for Audio Recording permission.
- [ ] **Location Permission**: App prompts for `ACCESS_FINE_LOCATION` (Precise Location).
- [ ] **TTS Engine**: Verifies audio playback through phone speaker or connected earphones.

### 2. Scene Understanding (CameraX)
- [ ] Camera preview renders smoothly without stretching or orientation errors.
- [ ] Tapping **[ START CAMERA ]** captures frames and receives concise obstacle announcements.
- [ ] Obstacle announcements are debounced (no continuous audio spam).

### 3. Safe Path Navigation & Real Phone GPS
- [ ] **GPS Provider**: Location indicator displays `REAL GPS` (not IP Geolocation / Mock).
- [ ] **Voice Command**: Tap mic and speak *"Navigate to Nagpur Railway Station"* or *"मुझे नागपुर रेलवे स्टेशन लेकर चलो"*.
- [ ] **Route Selection**: Shows candidate routes with accessibility scores and selects safest route.
- [ ] **Turn Guidance**:
  - Emits initial guidance.
  - Emits 30-meter approach warning when walking towards a turn.
  - Emits 10-meter immediate turn warning at intersection.
  - Emits arrival announcement when within 15 meters of destination.
- [ ] **Stop Command**: Tapping Stop or saying *"Stop navigation"* halts guidance cleanly.

### 4. Emergency SOS Workflow
- [ ] Tapping **[ EMERGENCY SOS ]** or saying *"Emergency"* / *"मदद करो"* moves to confirmation screen.
- [ ] Voice prompt: *"Emergency alert will be sent. Say confirm to continue or cancel to stop."*
- [ ] Saying *"Confirm"* / *"पुष्टि करो"* fetches real GPS fix and registers mock SOS event.
- [ ] Saying *"Cancel"* / *"रद्द करो"* cancels without sending alerts.

### 5. Multilingual Localization
- [ ] Switch language to **Hindi (hi-IN)**: UI labels and voice prompts switch to Hindi.
- [ ] Switch language to **Marathi (mr-IN)**: UI labels and voice prompts switch to Marathi.
- [ ] Switch language to **English (en-IN)**: UI labels and voice prompts switch to English.

---

## ⚠️ Notes for Physical Testing
- **True GPS Lock**: GPS satellite acquisition requires clear sky visibility (outdoor test recommended).
- **Emergency Safety**: In accordance with system safety standards, emergency alerts default to `MOCK_ALERT` to prevent unintentional emergency service dispatching.
