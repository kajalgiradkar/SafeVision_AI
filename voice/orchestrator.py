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
from backend.app.services.navigation_service import NavigationService
from backend.app.schemas.navigation import RouteSearchRequest, OriginLocation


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
        scene_service=None,
        default_language: SupportedLanguage = SupportedLanguage.ENGLISH
    ):
        self.current_language: SupportedLanguage = default_language
        self.cmd_mgr = command_manager or VoiceCommandManager(default_language=default_language)
        self.out_mgr = output_manager or VoiceOutputManager(default_language=default_language)
        self.nav_service = navigation_service or NavigationService()
        self.emergency_service = emergency_service or EmergencyService()
        self.scene_service = scene_service
        self.state: AssistantState = AssistantState.IDLE
        self._current_destination: Optional[str] = None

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

        # 5. Stop Navigation
        if cmd.command_type == CommandType.STOP:
            if self.state == AssistantState.NAVIGATING:
                self.nav_service.reset_status()
                self.state = AssistantState.IDLE
                msg = ResponseLocalizer.localize("navigation_stopped", self.current_language)
            else:
                msg = ResponseLocalizer.localize("no_active_navigation", self.current_language)
            self.out_mgr.speak(msg, priority=SpeechPriority.NAVIGATION_INSTRUCTION, language=self.current_language)
            return {"status": "stopped", "message": msg}

        # 6. Location Inquiry
        if cmd.command_type == CommandType.LOCATION:
            loc = self.emergency_service._get_current_location()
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

                # Announce found routes
                found_msg = ResponseLocalizer.localize_routes_found(
                    len(result.routes),
                    result.destination_address,
                    self.current_language
                )
                self.out_mgr.speak(found_msg, priority=SpeechPriority.NAVIGATION_INSTRUCTION, language=self.current_language)

                # Announce each route
                for r in result.routes:
                    r_text = ResponseLocalizer.localize_route_summary(
                        r.route_id,
                        r.summary,
                        r.distance,
                        r.accessibility_score,
                        self.current_language
                    )
                    self.out_mgr.speak(r_text, priority=SpeechPriority.ACCESSIBILITY_INFO, language=self.current_language)

                # Announce recommended safest route
                best_route = next((r for r in result.routes if r.route_id == result.recommended_route_id), result.routes[0])
                rec_msg = ResponseLocalizer.localize_route_recommended(
                    best_route.route_id,
                    best_route.summary,
                    best_route.accessibility_score,
                    self.current_language
                )
                self.out_mgr.speak(rec_msg, priority=SpeechPriority.NAVIGATION_INSTRUCTION, language=self.current_language)

                return {
                    "status": "navigating",
                    "destination": result.destination_address,
                    "recommended_route_id": result.recommended_route_id,
                    "routes": [r.model_dump() for r in result.routes]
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
