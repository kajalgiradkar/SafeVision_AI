# assistant_cli.py
"""
SafeVision AI — Standalone Multilingual Voice Assistant CLI Entrypoint.
Supports English (en-IN), Hindi (hi-IN), and Marathi (mr-IN).
Features Real-time Multilingual Turn-by-Turn Navigation Engine with GPS Simulation.
"""
import sys
import time
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent
NAV_DIR = ROOT / "AI Accessibility + Safe Path Recomendation"
for p in (str(ROOT), str(NAV_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from voice.orchestrator import SafeVisionOrchestrator, AssistantState
from voice.output_manager import SpeechPriority
from multilingual.language_config import SupportedLanguage, normalize_language
from multilingual.response_localizer import ResponseLocalizer
from navigation.navigation_simulator import NavigationSimulator


def run_navigation_simulation_session(orchestrator: SafeVisionOrchestrator, auto_play: bool = True, step_delay: float = 1.0):
    """
    Run an active turn-by-turn navigation session using the NavigationSimulator.
    Moves step-by-step through the actual selected Route and its RouteStep objects.
    """
    active_route = orchestrator.nav_service._active_route
    dest = orchestrator._current_destination or "Destination"

    if not active_route:
        print("[Navigation] No active route available for simulation.")
        return

    simulator = NavigationSimulator(
        route=active_route,
        navigator=orchestrator.nav_service.navigator,
        step_interval_meters=15.0,
        destination_name=dest
    )

    total_pts = simulator.get_total_waypoints()
    print("\n" + "=" * 60)
    print("  [DEMO GPS] ACTIVE TURN-BY-TURN SIMULATION")
    print(f"  Destination : {dest}")
    print(f"  Route       : {active_route.summary}")
    print(f"  Distance    : {active_route.distance_text} | Duration: {active_route.duration_text}")
    print(f"  Steps       : {len(active_route.steps)} turn-by-turn guidance steps")
    print(f"  Waypoints   : {total_pts} simulated GPS path points")
    print("  Mode Note   : [DEMO GPS] Active (Simulated walking coordinates)")
    print("=" * 60 + "\n", flush=True)

    step_num = 0
    while not simulator.is_finished() and orchestrator.state == AssistantState.NAVIGATING:
        step_num += 1
        loc, update = simulator.tick()
        if not loc or not update:
            break

        print(
            f"[DEMO GPS #{step_num}/{total_pts}] ({loc[0]:.5f}, {loc[1]:.5f}) | "
            f"Event: {update.event.value:<10} | "
            f"Remaining: {update.distance_remaining_total:.0f}m | "
            f"Step {update.step_index + 1}/{update.total_steps}",
            flush=True
        )

        if update.should_announce and update.announcement_text:
            clean_text = ResponseLocalizer.clean_navigation_instruction(update.announcement_text)
            print(f"  >>> [VOICE DIRECTIVE] '{clean_text}'", flush=True)

        # Process update through orchestrator for TTS and state tracking
        res = orchestrator.process_navigation_location(loc[0], loc[1])

        if res.get("status") == "arrived" or update.is_arrived:
            print(f"\n[DEMO GPS] Arrival confirmed! Destination '{dest}' reached.", flush=True)
            break

        if auto_play:
            time.sleep(step_delay)

    print("\n" + "=" * 60, flush=True)
    print("  [DEMO GPS] NAVIGATION SESSION COMPLETED", flush=True)
    print("=" * 60 + "\n", flush=True)


def run_assistant(mode: str = "demo"):
    print("==================================================")
    print("     SafeVision AI — Multilingual Voice Assistant  ")
    print("==================================================")
    print("Supported Languages: English (en-IN) | हिन्दी (hi-IN) | मराठी (mr-IN)")

    orchestrator = SafeVisionOrchestrator(default_language=SupportedLanguage.ENGLISH)
    has_real_gps = orchestrator.location_tracker.is_real_gps_available()

    if mode.lower() == "live" and has_real_gps:
        active_mode = "LIVE GPS"
        print("Navigation Mode    : [LIVE GPS] (Physical Hardware GNSS/GPS connected)")
    elif mode.lower() == "live" and not has_real_gps:
        active_mode = "DEMO GPS"
        print("Navigation Mode    : [DEMO GPS] (Hardware GPS unavailable on this PC -> DEMO mode)")
    else:
        active_mode = "DEMO GPS"
        print("Navigation Mode    : [DEMO GPS] (Simulation Mode for PC/Testing)")

    print("\nSample Voice Commands:")
    print("  • English : 'Navigate to Nagpur Station' | 'Where am I?' | 'Describe surroundings' | 'Emergency' | 'Use English'")
    print("  • हिन्दी   : 'मुझे नागपुर रेलवे स्टेशन लेकर चलो' | 'मैं कहाँ हूँ?' | 'आसपास का बताओ' | 'मदद करो' | 'हिंदी में बोलो'")
    print("  • मराठी    : 'मला नागपूर रेल्वे स्टेशनला घेऊन चला' | 'मी कुठे आहे?' | 'आसपासचे वर्णन करा' | 'मदत करा' | 'मराठीत बोला'")
    print("  • Controls : 'Repeat' / 'दोहराओ' / 'पुन्हा सांगा' | 'Stop' / 'रुको' / 'थांबा'")
    print("  • Type 'quit' or 'exit' to exit.")
    print("==================================================\n", flush=True)

    welcome_msg = ResponseLocalizer.localize("welcome", orchestrator.current_language)
    orchestrator.out_mgr.speak(welcome_msg, priority=SpeechPriority.GENERAL_INFO)

    while True:
        try:
            current_lang = orchestrator.current_language
            status_tag = f"[{active_mode}]" if orchestrator.state == AssistantState.NAVIGATING else ""
            print(f"\n[Assistant ({current_lang.value}) {status_tag}] Listening for voice command (or type below)...", flush=True)
            listen_res = orchestrator.cmd_mgr.listen(prompt="Listening...", max_attempts=1)
            if isinstance(listen_res, tuple):
                user_text, detected_lang = listen_res
            else:
                user_text, detected_lang = listen_res, None

            if not user_text:
                try:
                    user_text = input("User Input > ").strip()
                    detected_lang = None
                except (EOFError, KeyboardInterrupt):
                    break

            if not user_text:
                continue

            if user_text.lower() in ("quit", "exit"):
                if orchestrator.state == AssistantState.NAVIGATING:
                    orchestrator.stop_background_navigation()
                    orchestrator.nav_service.stop_navigation()
                goodbye_msg = ResponseLocalizer.localize("goodbye", orchestrator.current_language)
                orchestrator.out_mgr.speak(goodbye_msg, priority=SpeechPriority.GENERAL_INFO)
                print("[Assistant] Session ended.")
                break

            print(f"[User Input] '{user_text}'", flush=True)
            result = orchestrator.handle_text_command(user_text, language=detected_lang)
            print(f"[Assistant Status] {result.get('status')}: {result.get('message', '')}", flush=True)

            # If user initiated navigation:
            if result.get("status") == "navigating" and orchestrator.state == AssistantState.NAVIGATING:
                if active_mode == "LIVE GPS":
                    print("\n[LIVE GPS] Starting background GPS tracking worker... Assistant remains ready for ongoing voice commands.", flush=True)
                    orchestrator.start_background_navigation(interval_seconds=1.0)
                else:
                    print("\n[DEMO GPS] Starting background turn-by-turn simulation... Assistant remains ready for ongoing voice commands.", flush=True)
                    orchestrator.start_background_simulation(step_delay=1.0)

        except (KeyboardInterrupt, EOFError):
            print("\n[Assistant] Exiting...")
            break
        except Exception as e:
            print(f"[Assistant Error] {e}")


if __name__ == "__main__":
    cli_mode = "demo"
    if len(sys.argv) > 1 and sys.argv[1].lower() in ("--live", "live", "-l"):
        cli_mode = "live"
    run_assistant(mode=cli_mode)

