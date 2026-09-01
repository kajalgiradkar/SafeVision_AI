# voice/orchestrator.py
import sys
from enum import Enum
from pathlib import Path
from typing import Optional, Dict, Any

ROOT = Path(__file__).resolve().parents[1]
NAV_DIR = ROOT / "AI Accessibility + Safe Path Recomendation"
for p in (str(ROOT), str(NAV_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from voice.command_manager import VoiceCommandManager, CommandType, ParsedCommand
from voice.output_manager import VoiceOutputManager, SpeechPriority
from multilingual.language_config import SupportedLanguage, normalize_language
from multilingual.response_localizer import ResponseLocalizer
from emergency.emergency_service import EmergencyService
from emergency.emergency_event import EmergencyStatus
from navigation.turn_by_turn_navigator import NavigationEvent
from backend.app.services.navigation_service import NavigationService
from backend.app.schemas.navigation import RouteSearchRequest, OriginLocation


from location.location_tracker import LocationTracker, LocationReading


class AssistantState(str, Enum):
    IDLE = "IDLE"
    NAVIGATING = "NAVIGATING"
    EMERGENCY_PENDING = "EMERGENCY_PENDING"
    EMERGENCY_ACTIVE = "EMERGENCY_ACTIVE"


class SafeVisionOrchestrator:
    def __init__(
        self,
        command_manager: Optional[VoiceCommandManager] = None,
        output_manager: Optional[VoiceOutputManager] = None,
        navigation_service: Optional[NavigationService] = None,
        emergency_service: Optional[EmergencyService] = None,
        location_tracker: Optional[LocationTracker] = None,
        scene_service=None,
        default_language: SupportedLanguage = SupportedLanguage.ENGLISH
    ):
        self.current_language: SupportedLanguage = default_language
        self.cmd_mgr = command_manager or VoiceCommandManager(default_language=default_language)
        self.out_mgr = output_manager or VoiceOutputManager(default_language=default_language)
        self.nav_service = navigation_service or NavigationService()
        self.emergency_service = emergency_service or EmergencyService()
        self.location_tracker = location_tracker or LocationTracker()
        self.scene_service = scene_service
        self.state: AssistantState = AssistantState.IDLE
        self._current_destination: Optional[str] = None
        self._last_stale_warning_time: float = 0.0
        self._sim_running: bool = False
        self._sim_thread = None

    def set_language(self, language: SupportedLanguage):
        """Update system-wide language preference across STT, TTS and Orchestrator."""
        self.current_language = language
        self.cmd_mgr.set_language(language)
        self.out_mgr.set_language(language)

    def _get_scene_service(self):
        if self.scene_service is not None:
            return self.scene_service
        try:
            from backend.app.services.scene_service import SceneService
            self.scene_service = SceneService()
            return self.scene_service
        except Exception as exc:
            print(f"[Orchestrator] Scene service initialization: {exc}")
            return None

    def handle_text_command(self, text: str, language: Optional[SupportedLanguage] = None) -> Dict[str, Any]:
        """Parse raw text and execute corresponding workflow, preserving or updating language context."""
        parsed = self.cmd_mgr.parse_command(text)
        if language is not None:
            parsed.detected_language = language
        return self.execute_command(parsed)

    def execute_command(self, cmd: ParsedCommand) -> Dict[str, Any]:
        """Dispatch parsed command based on system state and command type with multilingual support."""
        # 1. Language Switching Directive (explicit)
        if cmd.command_type == CommandType.LANGUAGE_SWITCH and cmd.target_language:
            self.set_language(cmd.target_language)
            msg = ResponseLocalizer.localize("language_switched", self.current_language)
            self.out_mgr.speak(msg, priority=SpeechPriority.GENERAL_INFO, language=self.current_language, force=True)
            return {
                "status": "language_switched",
                "language": self.current_language.value,
                "message": msg
            }

        # Auto-update active session language from detected language
        if cmd.detected_language:
            self.set_language(cmd.detected_language)

        lang = self.current_language

        # 2. State-Specific Emergency Confirmation / Cancellation
        if self.state == AssistantState.EMERGENCY_PENDING:
            if cmd.command_type == CommandType.CONFIRM:
                event = self.emergency_service.confirm()
                self.state = AssistantState.EMERGENCY_ACTIVE
                msg = ResponseLocalizer.localize("emergency_activated", self.current_language)
                self.out_mgr.speak(msg, priority=SpeechPriority.EMERGENCY, language=self.current_language, force=True)
                return {"status": "emergency_activated", "message": msg, "event": event.model_dump()}

            elif cmd.command_type == CommandType.CANCEL:
                event = self.emergency_service.cancel(reason="cancelled_by_user_voice")
                self.state = AssistantState.IDLE
                msg = ResponseLocalizer.localize("emergency_cancelled", self.current_language)
                self.out_mgr.speak(msg, priority=SpeechPriority.EMERGENCY, language=self.current_language, force=True)
                return {"status": "emergency_cancelled", "message": msg, "event": event.model_dump()}

        # 3. Universal Emergency Trigger
        if cmd.command_type == CommandType.EMERGENCY:
            nav_context = None
            if self.state == AssistantState.NAVIGATING:
                nav_context = self.nav_service.get_status().model_dump()

            event = self.emergency_service.activate(
                source="voice",
                require_confirmation=True,
                navigation_context=nav_context
            )
            self.state = AssistantState.EMERGENCY_PENDING
            msg = ResponseLocalizer.localize("emergency_prompt", self.current_language)
            self.out_mgr.speak(msg, priority=SpeechPriority.EMERGENCY, language=self.current_language, force=True)
            return {"status": "confirmation_required", "message": msg, "event": event.model_dump()}

        # 4. Repeat Last Spoken Message
        if cmd.command_type == CommandType.REPEAT:
            self.out_mgr.repeat(language=self.current_language)
            return {"status": "repeated", "last_spoken": self.out_mgr.last_spoken_text}

        # 5. Stop Navigation / Cancel Navigation
        if cmd.command_type in (CommandType.STOP, CommandType.CANCEL):
            if self.state == AssistantState.NAVIGATING:
                self.stop_background_navigation()
                self.nav_service.stop_navigation()
                self.state = AssistantState.IDLE
                self._current_destination = None
                msg = ResponseLocalizer.localize("navigation_stopped", self.current_language)
            else:
                msg = ResponseLocalizer.localize("no_active_navigation", self.current_language)
            self.out_mgr.speak(msg, priority=SpeechPriority.NAVIGATION_INSTRUCTION, language=self.current_language)
            return {"status": "stopped", "message": msg}

        # 6. Location Inquiry
        if cmd.command_type == CommandType.LOCATION:
            loc = self.emergency_service._get_current_location()
            if self.state == AssistantState.NAVIGATING and self._current_destination:
                nav_status = self.nav_service.get_status()
                curr_inst = nav_status.next_instruction or self.nav_service.get_current_instruction()
                dist_rem = nav_status.distance_remaining or "unknown"
                msg = ResponseLocalizer.localize_navigation_progress(
                    destination=self._current_destination,
                    instruction=curr_inst,
                    distance=dist_rem,
                    lang=self.current_language
                )
            else:
                msg = ResponseLocalizer.localize_location(
                    loc.address if loc.is_available else None,
                    self.current_language,
                    provider=loc.provider
                )
            self.out_mgr.speak(msg, priority=SpeechPriority.GENERAL_INFO, language=self.current_language)
            return {"status": "location", "message": msg, "location": loc.model_dump()}

        # 7. Scene Description Inquiry
        if cmd.command_type == CommandType.SCENE_DESCRIPTION:
            msg = ResponseLocalizer.localize("scene_prompt", self.current_language)
            self.out_mgr.speak(msg, priority=SpeechPriority.GENERAL_INFO, language=self.current_language)
            return {"status": "scene_requested", "message": msg}

        # 8. Navigation Directive
        if cmd.command_type == CommandType.NAVIGATION:
            destination = cmd.destination
            if not destination:
                msg = ResponseLocalizer.localize("destination_prompt", self.current_language)
                self.out_mgr.speak(msg, priority=SpeechPriority.NAVIGATION_INSTRUCTION, language=self.current_language)
                return {"status": "destination_required", "message": msg}

            # Fetch current location for origin coordinates
            loc = self.emergency_service._get_current_location()
            if not loc.is_available or loc.latitude is None:
                origin_lat, origin_lng = 21.1458, 79.0882
            else:
                origin_lat, origin_lng = loc.latitude, loc.longitude

            req = RouteSearchRequest(
                origin=OriginLocation(latitude=origin_lat, longitude=origin_lng),
                destination=destination
            )

            try:
                result = self.nav_service.search_routes(req)
                self.state = AssistantState.NAVIGATING
                self._current_destination = result.destination_address

                best_route = next((r for r in result.routes if getattr(r, "route_id", None) == result.recommended_route_id), result.routes[0])
                dist_str = getattr(best_route, "distance", None) or getattr(best_route, "distance_text", "")
                clean_dest = result.destination_address.split(",")[0].strip()
                if self.current_language == SupportedLanguage.HINDI:
                    start_msg = f"{clean_dest}। दूरी {dist_str}।"
                elif self.current_language == SupportedLanguage.MARATHI:
                    start_msg = f"{clean_dest}. अंतर {dist_str}."
                else:
                    start_msg = f"{clean_dest}. {dist_str}."

                self.out_mgr.speak(start_msg, priority=SpeechPriority.NAVIGATION_INSTRUCTION, language=self.current_language)

                first_instruction = self.nav_service.get_current_instruction()
                if first_instruction:
                    clean_first = ResponseLocalizer.clean_navigation_instruction(first_instruction)
                    if self.current_language in (SupportedLanguage.HINDI, SupportedLanguage.MARATHI):
                        clean_first = ResponseLocalizer.translate_maneuver(clean_first, self.current_language)
                    self.out_mgr.speak(clean_first, priority=SpeechPriority.NAVIGATION_INSTRUCTION, language=self.current_language)

                return {
                    "status": "navigating",
                    "destination": result.destination_address,
                    "recommended_route_id": getattr(result, "recommended_route_id", 1),
                    "routes": [
                        r.model_dump() if hasattr(r, "model_dump") else (r.to_dict() if hasattr(r, "to_dict") else str(r))
                        for r in result.routes
                    ],
                    "first_instruction": first_instruction
                }
            except Exception as exc:
                err_msg = f"Could not find routes to {destination}: {str(exc)}"
                fail_msg = ResponseLocalizer.localize("navigation_failed", self.current_language)
                self.out_mgr.speak(fail_msg, priority=SpeechPriority.NAVIGATION_INSTRUCTION, language=self.current_language)
                return {"status": "navigation_failed", "error": err_msg}

        # 9. Unrecognized Command
        unknown_msg = ResponseLocalizer.localize("unknown_command", self.current_language)
        self.out_mgr.speak(unknown_msg, priority=SpeechPriority.GENERAL_INFO, language=self.current_language)
        return {"status": "unknown_command", "raw_text": cmd.raw_text, "message": unknown_msg}

    def start_background_navigation(self, interval_seconds: float = 1.0) -> bool:
        """
        Start continuous background location tracking and turn-by-turn guidance worker.
        Non-blocking: the assistant remains free to process incoming user voice commands.
        """
        if self.state != AssistantState.NAVIGATING:
            return False
        return self.location_tracker.start_tracking(
            callback=self._on_navigation_location_update,
            interval_seconds=interval_seconds
        )

    def start_background_simulation(self, step_delay: float = 1.0) -> bool:
        """
        Start continuous turn-by-turn navigation simulation along active route polyline in background.
        Non-blocking: main voice listener remains responsive to 'Where am I?', 'Stop', 'Repeat', etc.
        """
        if self.state != AssistantState.NAVIGATING:
            return False
        if self._sim_running:
            return True

        active_route = self.nav_service._active_route
        dest = self._current_destination or "Destination"
        if not active_route:
            return False

        import threading
        self._sim_running = True

        def _sim_worker():
            from navigation.navigation_simulator import NavigationSimulator
            simulator = NavigationSimulator(
                route=active_route,
                navigator=self.nav_service.navigator,
                step_interval_meters=15.0,
                destination_name=dest
            )
            while self._sim_running and not simulator.is_finished() and self.state == AssistantState.NAVIGATING:
                loc, update = simulator.tick()
                if not loc or not update:
                    break
                res = self.process_navigation_location(loc[0], loc[1])
                if res.get("status") == "arrived" or update.is_arrived:
                    break
                import time
                time.sleep(step_delay)
            self._sim_running = False

        self._sim_thread = threading.Thread(target=_sim_worker, daemon=True, name="NavSimulationWorker")
        self._sim_thread.start()
        return True

    def stop_background_navigation(self):
        """Cleanly terminate background location tracking or simulation."""
        self._sim_running = False
        self.location_tracker.stop_tracking()

    def _on_navigation_location_update(self, reading: LocationReading):
        """Internal callback invoked by background LocationTracker."""
        if self.state != AssistantState.NAVIGATING:
            return

        if not reading.is_valid or reading.latitude is None or reading.longitude is None:
            now = time.time()
            if reading.is_stale and (now - self._last_stale_warning_time > 25.0):
                self._last_stale_warning_time = now
                stale_msg = ResponseLocalizer.localize_navigation_gps_stale(self.current_language)
                self.out_mgr.speak(stale_msg, priority=SpeechPriority.GENERAL_INFO, language=self.current_language)
            return

        self.process_navigation_location(reading.latitude, reading.longitude)

    def process_camera_frame(self, frame) -> Dict[str, Any]:
        """Process video frame and announce critical safety events localized in the active language."""
        scene_svc = self._get_scene_service()
        if scene_svc is None:
            return {"status": "scene_service_unavailable"}

        analysis = scene_svc.analyze_frame(frame)

        # Localize and speak immediate hazard events
        for event in analysis.safety_events:
            if event.type == "hazard":
                loc_warning = ResponseLocalizer.localize_hazard(
                    event.object,
                    event.direction,
                    event.distance,
                    self.current_language
                )
                self.out_mgr.speak(loc_warning, priority=SpeechPriority.IMMEDIATE_HAZARD, language=self.current_language)

        return analysis.model_dump()

    def process_navigation_location(self, latitude: float, longitude: float) -> Dict[str, Any]:
        """
        Process incoming GPS/simulated coordinate during active navigation and announce turn directives.
        """
        if self.state != AssistantState.NAVIGATING:
            return {"status": "not_navigating"}

        update = self.nav_service.update_location(latitude, longitude)

        if update.is_arrived:
            self.stop_background_navigation()
            self.state = AssistantState.IDLE
            if update.should_announce:
                dest = self._current_destination or "Destination"
                arrived_msg = ResponseLocalizer.localize_navigation_arrived(dest, self.current_language)
                self.out_mgr.speak(arrived_msg, priority=SpeechPriority.NAVIGATION_INSTRUCTION, language=self.current_language, force=True)
            self._current_destination = None
            return {
                "status": "arrived",
                "update": update.to_dict()
            }

        if update.is_off_route:
            if update.should_announce:
                off_msg = ResponseLocalizer.localize_navigation_off_route(self.current_language)
                self.out_mgr.speak(off_msg, priority=SpeechPriority.NAVIGATION_INSTRUCTION, language=self.current_language)

                # Attempt automatic reroute
                dest = self._current_destination or "Destination"
                reroute_res = self.nav_service.reroute(latitude, longitude)
                if reroute_res:
                    reroute_msg = ResponseLocalizer.localize_navigation_rerouting(dest, self.current_language)
                    self.out_mgr.speak(reroute_msg, priority=SpeechPriority.NAVIGATION_INSTRUCTION, language=self.current_language)
                else:
                    unavail_msg = ResponseLocalizer.localize_navigation_reroute_unavailable(self.current_language)
                    self.out_mgr.speak(unavail_msg, priority=SpeechPriority.NAVIGATION_INSTRUCTION, language=self.current_language)

            return {
                "status": "off_route",
                "update": update.to_dict()
            }

        if update.should_announce and update.announcement_text:
            if update.event == NavigationEvent.APPROACH:
                dist_round = max(10, int(round(update.distance_to_step_end / 10.0) * 10))
                msg = ResponseLocalizer.localize_navigation_approach(dist_round, update.instruction, self.current_language)
            elif update.event == NavigationEvent.TURN_NOW:
                msg = ResponseLocalizer.localize_navigation_turn_now(update.instruction, self.current_language)
            else:
                msg = ResponseLocalizer.clean_navigation_instruction(update.announcement_text)
            self.out_mgr.speak(msg, priority=SpeechPriority.NAVIGATION_INSTRUCTION, language=self.current_language)

        return {
            "status": "navigating",
            "update": update.to_dict()
        }


