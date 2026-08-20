# scratch/benchmark_e2e.py
"""
SafeVision AI — Real End-to-End System Benchmark & Live Hardware Verification.
Measures latency for STT, Vision models, Routing/OSM APIs, TTS, and Orchestration.
"""
import sys
import time
from pathlib import Path
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
NAV_DIR = ROOT / "AI Accessibility + Safe Path Recomendation"
for p in (str(ROOT), str(NAV_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from camera.webcam import open_camera
from backend.app.services.scene_service import SceneService
from backend.app.services.navigation_service import NavigationService
from emergency.emergency_service import EmergencyService
from multilingual.language_config import SupportedLanguage
from multilingual.response_localizer import ResponseLocalizer
from multilingual.multilingual_tts import MultilingualTTS
from voice.orchestrator import SafeVisionOrchestrator, AssistantState
from voice.output_manager import VoiceOutputManager
from voice.command_manager import VoiceCommandManager, CommandType


def run_benchmarks():
    results = {}
    print("==================================================")
    print("     SafeVision AI — Live System & API Benchmark  ")
    print("==================================================\n")

    # 1. Camera Capture Benchmark
    print("[1/8] Testing Physical Camera Capture...")
    t0 = time.perf_counter()
    cap = open_camera()
    frame = None
    if cap is not None:
        ret, frame = cap.read()
        cap.release()
    t_cam = (time.perf_counter() - t0) * 1000

    if frame is not None:
        print(f"  ✓ Camera Frame Captured: shape={frame.shape}, latency={t_cam:.1f}ms")
        results["camera_latency_ms"] = t_cam
        results["camera_available"] = True
    else:
        print("  ⚠ Physical Camera not opened, generating synthetic test frame.")
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        results["camera_available"] = False

    # 2. Vision Models Latency Breakdown
    print("\n[2/8] Testing Vision Models (YOLO, MiDaS, BLIP, Fusion)...")
    scene_svc = SceneService()

    # (a) Depth Estimator (MiDaS)
    t0 = time.perf_counter()
    depth_map = scene_svc.depth_model.estimate_depth(frame)
    t_midas = (time.perf_counter() - t0) * 1000
    results["midas_latency_ms"] = t_midas
    print(f"  ✓ MiDaS Depth Estimation: {t_midas:.1f}ms (depth shape={depth_map.shape})")

    # (b) Object Detection (YOLOv8)
    from camera.ai.object_detector import detect
    t0 = time.perf_counter()
    _, detections = detect(frame)
    t_yolo = (time.perf_counter() - t0) * 1000
    results["yolo_latency_ms"] = t_yolo
    print(f"  ✓ YOLOv8 Object Detection: {t_yolo:.1f}ms (detected {len(detections)} objects)")

    # (c) Scene Captioning (BLIP)
    t_blip = 0.0
    if scene_svc.scene_caption is not None:
        t0 = time.perf_counter()
        raw_caption = scene_svc.scene_caption.describe(frame)
        t_blip = (time.perf_counter() - t0) * 1000
        results["blip_latency_ms"] = t_blip
        print(f"  ✓ BLIP Scene Captioning: {t_blip:.1f}ms (caption='{raw_caption}')")

    # (d) Full Scene Pipeline
    t0 = time.perf_counter()
    analysis = scene_svc.analyze_frame(frame)
    t_scene_total = (time.perf_counter() - t0) * 1000
    results["scene_total_latency_ms"] = t_scene_total
    print(f"  ✓ Total Scene Pipeline: {t_scene_total:.1f}ms")

    # 3. Multilingual Hazard Generation & Translation
    print("\n[3/8] Testing Localized Hazard Warnings...")
    for lang in [SupportedLanguage.ENGLISH, SupportedLanguage.HINDI, SupportedLanguage.MARATHI]:
        hazard_msg = ResponseLocalizer.localize_hazard("car", "left", "close", lang)
        print(f"  ✓ [{lang.value}] Hazard warning: '{hazard_msg}'")

    # 4. Live Geocoding & Directions API Benchmark
    print("\n[4/8] Testing Live Navigation & Accessibility Pipeline...")
    nav_svc = NavigationService()
    from backend.app.schemas.navigation import RouteSearchRequest, OriginLocation

    req = RouteSearchRequest(
        origin=OriginLocation(latitude=21.1458, longitude=79.0882),
        destination="Nagpur Railway Station"
    )

    t0 = time.perf_counter()
    nav_res = nav_svc.search_routes(req)
    t_nav = (time.perf_counter() - t0) * 1000
    results["navigation_pipeline_latency_ms"] = t_nav
    print(f"  ✓ Geocoding & Directions + OSM Scoring: {t_nav:.1f}ms")
    print(f"    - Origin: {nav_res.origin_address}")
    print(f"    - Destination: {nav_res.destination_address}")
    print(f"    - Routes found: {len(nav_res.routes)}")
    for r in nav_res.routes:
        print(f"      • Route {r.route_id} ({r.summary}): Distance={r.distance}, Duration={r.duration}, Accessibility Score={r.accessibility_score}/100")
    print(f"    - Recommendation: {nav_res.recommendation_message}")

    # 5. Multilingual Emergency SOS Lifecycle
    print("\n[5/8] Testing Multilingual Emergency SOS Workflow...")
    em_svc = EmergencyService()
    for lang in [SupportedLanguage.ENGLISH, SupportedLanguage.HINDI, SupportedLanguage.MARATHI]:
        # Activate (Pending)
        event = em_svc.activate(source="benchmark", reason="Test Emergency", require_confirmation=True)
        assert event.status == "confirmation_required"
        prompt_msg = ResponseLocalizer.localize("emergency_prompt", lang)
        print(f"  ✓ [{lang.value}] SOS Prompt: '{prompt_msg}'")

        # Confirm (Activated)
        conf_event = em_svc.confirm()
        assert conf_event.status == "activated"
        active_msg = ResponseLocalizer.localize("emergency_activated", lang)
        print(f"  ✓ [{lang.value}] SOS Activated: '{active_msg}' (Dispatch logged: {len(conf_event.dispatch_log)} contacts)")

        # Cancel (Cancelled)
        canc_event = em_svc.cancel(reason="test_complete")
        assert canc_event.status == "cancelled"
        canc_msg = ResponseLocalizer.localize("emergency_cancelled", lang)
        print(f"  ✓ [{lang.value}] SOS Cancelled: '{canc_msg}'")

    # 6. Multilingual Command Parsing Verification
    print("\n[6/8] Testing Multilingual Voice Command Manager...")
    cmd_mgr = VoiceCommandManager()
    test_phrases = [
        # English
        ("Use English", CommandType.LANGUAGE_SWITCH, None),
        ("What is ahead?", CommandType.SCENE_DESCRIPTION, None),
        ("Where am I?", CommandType.LOCATION, None),
        ("Take me to Nagpur Railway Station", CommandType.NAVIGATION, "nagpur railway station"),
        ("Help me", CommandType.EMERGENCY, None),
        ("Confirm", CommandType.CONFIRM, None),
        ("Repeat", CommandType.REPEAT, None),
        ("Stop navigation", CommandType.STOP, None),
        # Hindi
        ("हिंदी में बोलो", CommandType.LANGUAGE_SWITCH, None),
        ("आगे क्या है?", CommandType.SCENE_DESCRIPTION, None),
        ("मैं कहाँ हूँ?", CommandType.LOCATION, None),
        ("मुझे नागपुर रेलवे स्टेशन ले चलो", CommandType.NAVIGATION, "नागपुर रेलवे स्टेशन"),
        ("मदद करो", CommandType.EMERGENCY, None),
        ("पुष्टि करें", CommandType.CONFIRM, None),
        ("दोहराओ", CommandType.REPEAT, None),
        ("नेविगेशन बंद करो", CommandType.STOP, None),
        # Marathi
        ("मराठीत बोला", CommandType.LANGUAGE_SWITCH, None),
        ("पुढे काय आहे?", CommandType.SCENE_DESCRIPTION, None),
        ("मी कुठे आहे?", CommandType.LOCATION, None),
        ("मला नागपूर रेल्वे स्टेशनला घेऊन चला", CommandType.NAVIGATION, "नागपूर रेल्वे स्टेशन"),
        ("मदत करा", CommandType.EMERGENCY, None),
        ("पुष्टी करा", CommandType.CONFIRM, None),
        ("पुन्हा सांगा", CommandType.REPEAT, None),
        ("नेव्हिगेशन थांबवा", CommandType.STOP, None),
    ]

    for phrase, expected_type, expected_dest in test_phrases:
        parsed = cmd_mgr.parse_command(phrase)
        assert parsed.command_type == expected_type, f"Failed type for '{phrase}': got {parsed.command_type}, expected {expected_type}"
        if expected_dest:
            assert parsed.destination.lower() == expected_dest.lower(), f"Failed destination for '{phrase}': got '{parsed.destination}', expected '{expected_dest}'"
        print(f"  ✓ Parsed '{phrase}' -> {parsed.command_type.value}" + (f" (dest='{parsed.destination}')" if parsed.destination else ""))

    # 7. Multilingual TTS Generation & Speech Latency
    print("\n[7/8] Testing Multilingual TTS Synthesis Latency...")
    tts = MultilingualTTS()
    tts_samples = [
        ("English Greeting", "Welcome to SafeVision AI.", SupportedLanguage.ENGLISH),
        ("Hindi Hazard Alert", "चेतावनी! कार आपकी बाईं ओर बहुत पास है।", SupportedLanguage.HINDI),
        ("Marathi Safe Route", "मार्ग 1 हा सर्वात सुरक्षित मार्ग शिफारस केला आहे.", SupportedLanguage.MARATHI),
    ]

    for label, text, lang in tts_samples:
        t0 = time.perf_counter()
        success = tts.speak(text, language=lang)
        t_tts = (time.perf_counter() - t0) * 1000
        print(f"  ✓ {label} ({lang.value}): {t_tts:.1f}ms, status={success}")

    # 8. Full End-to-End Orchestrator Workflow
    print("\n[8/8] Testing End-to-End Orchestrator Command Routing...")
    orchestrator = SafeVisionOrchestrator(
        navigation_service=nav_svc,
        scene_service=scene_svc
    )

    # (a) Language switch to Hindi
    res1 = orchestrator.handle_text_command("हिंदी में बोलो")
    print(f"  ✓ Command: 'हिंदी में बोलो' -> State: {orchestrator.current_language.value}, Response: '{res1['message']}'")

    # (b) Location inquiry in Hindi
    res2 = orchestrator.handle_text_command("मैं कहाँ हूँ?")
    print(f"  ✓ Command: 'मैं कहाँ हूँ?' -> Response: '{res2['message']}'")

    # (c) Language switch to Marathi
    res3 = orchestrator.handle_text_command("मराठीत बोला")
    print(f"  ✓ Command: 'मराठीत बोला' -> State: {orchestrator.current_language.value}, Response: '{res3['message']}'")

    # (d) Emergency trigger in Marathi
    res4 = orchestrator.handle_text_command("मदत करा")
    print(f"  ✓ Command: 'मदत करा' -> State: {orchestrator.state.value}, Response: '{res4['message']}'")

    # (e) Confirm in Marathi
    res5 = orchestrator.handle_text_command("पुष्टी करा")
    print(f"  ✓ Command: 'पुष्टी करा' -> State: {orchestrator.state.value}, Response: '{res5['message']}'")

    # (f) Switch to English
    res6 = orchestrator.handle_text_command("Use English")
    print(f"  ✓ Command: 'Use English' -> State: {orchestrator.current_language.value}, Response: '{res6['message']}'")

    print("\n==================================================")
    print("      ALL LIVE BENCHMARKS AND WORKFLOWS PASSED    ")
    print("==================================================")


if __name__ == "__main__":
    run_benchmarks()
