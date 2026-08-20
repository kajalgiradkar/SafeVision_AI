# scratch/verify_cli_workflow.py
import sys
from pathlib import Path
from unittest.mock import MagicMock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from voice.orchestrator import SafeVisionOrchestrator, AssistantState
from voice.output_manager import VoiceOutputManager
from multilingual.language_config import SupportedLanguage
from emergency.emergency_event import EmergencyLocation
from backend.app.schemas.navigation import RouteSearchResponse, RouteItem

def verify_workflows():
    print("==================================================")
    print("   SafeVision AI — Verification of Voice/Text Workflows")
    print("==================================================")
    
    mock_tts = MagicMock()
    out_mgr = VoiceOutputManager(tts_engine=mock_tts)
    orchestrator = SafeVisionOrchestrator(output_manager=out_mgr, default_language=SupportedLanguage.ENGLISH)
    
    # Mock emergency location to avoid network delay
    orchestrator.emergency_service._get_current_location = MagicMock(return_value=EmergencyLocation(
        latitude=21.1458, longitude=79.0882, address="Sitabuldi, Nagpur", is_available=True
    ))
    
    # Mock navigation search_routes to return valid routes for test destinations
    orchestrator.nav_service.search_routes = MagicMock(return_value=RouteSearchResponse(
        origin_address="Nagpur Center",
        destination_address="Amravati Railway Station",
        routes=[
            RouteItem(
                route_id=1, summary="Highway 6", distance="150 km", duration="2 hours",
                distance_meters=150000, duration_seconds=7200, accessibility_score=90,
                features={"footpath": True}, recommended=True
            )
        ],
        recommended_route_id=1,
        recommendation_message="Route 1 via Highway 6 is recommended."
    ))

    workflows = [
        # 1. "Main kahan hun"
        ("Main kahan hun", "location"),
        # 2. "Madad karo" -> "confirm"
        ("Madad karo", "confirmation_required"),
        ("confirm", "emergency_activated"),
        # 3. "Mi kuthe aahe"
        ("Mi kuthe aahe", "location"),
        # 4. "Madat kara" -> "radda kara"
        ("Madat kara", "confirmation_required"),
        ("radda kara", "emergency_cancelled"),
        # 5. "Mujhe Amravati Railway Station le chalo"
        ("Mujhe Amravati Railway Station le chalo", "navigating"),
        # Stop navigation
        ("ruko", "stopped"),
    ]

    all_passed = True
    for user_input, expected_status in workflows:
        print(f"\n[User Input] '{user_input}'")
        res = orchestrator.handle_text_command(user_input)
        status = res.get("status")
        msg = res.get("message", "")
        dest = res.get("destination", "")
        print(f"[Assistant Status] {status}: {msg}")
        if dest:
            print(f"[Destination] {dest}")
        
        if status != expected_status:
            print(f"FAILED: Expected status '{expected_status}', got '{status}'")
            all_passed = False
        else:
            print(f"PASSED: Status is '{status}'")

    print("\n==================================================")
    if all_passed:
        print("ALL VERIFIED WORKFLOWS PASSED SUCCESSFULLY!")
    else:
        print("SOME WORKFLOWS FAILED.")
    print("==================================================")

if __name__ == "__main__":
    verify_workflows()
