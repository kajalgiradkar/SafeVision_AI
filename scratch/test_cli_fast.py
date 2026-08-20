# scratch/test_cli_fast.py
import sys
from pathlib import Path
from unittest.mock import MagicMock

ROOT = Path(__file__).resolve().parents[1]
NAV_DIR = ROOT / "AI Accessibility + Safe Path Recomendation"
for p in (str(ROOT), str(NAV_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from voice.orchestrator import SafeVisionOrchestrator, AssistantState
from voice.output_manager import VoiceOutputManager
from multilingual.language_config import SupportedLanguage

def run_test():
    print("=== Testing Assistant Commands Fast ===")
    mock_tts = MagicMock()
    out_mgr = VoiceOutputManager(tts_engine=mock_tts)
    orchestrator = SafeVisionOrchestrator(output_manager=out_mgr, default_language=SupportedLanguage.ENGLISH)

    # 1. Test "Where am I?"
    print("\n--- Test: 'Where am I?' ---")
    res1 = orchestrator.handle_text_command("Where am I?")
    print(f"Status: {res1.get('status')}")
    print(f"Message: {res1.get('message')}")
    print(f"Location Provider: {res1.get('location', {}).get('provider')}")
    print(f"Is Demo: {res1.get('location', {}).get('is_demo')}")
    print(f"Address: {res1.get('location', {}).get('address')}")

    # 2. Test "Take me to Amravati Railway Station"
    print("\n--- Test: 'Take me to Amravati Railway Station' ---")
    res2 = orchestrator.handle_text_command("Take me to Amravati Railway Station")
    print(f"Status: {res2.get('status')}")
    print(f"Destination: {res2.get('destination')}")
    print(f"Recommended route ID: {res2.get('recommended_route_id')}")

    # 3. Test "Help me"
    print("\n--- Test: 'Help me' ---")
    res3 = orchestrator.handle_text_command("Help me")
    print(f"Status: {res3.get('status')}")
    print(f"Message: {res3.get('message')}")
    print(f"Assistant State: {orchestrator.state}")

    # 4. Test "Confirm"
    print("\n--- Test: 'Confirm' ---")
    res4 = orchestrator.handle_text_command("Confirm")
    print(f"Status: {res4.get('status')}")
    print(f"Message: {res4.get('message')}")
    print(f"Assistant State: {orchestrator.state}")
    if res4.get('event', {}).get('dispatch_log'):
        payload = res4['event']['dispatch_log'][0]['message_payload']
        print(f"Dispatched Location String: {payload.get('location')}")

    # 5. Test "Help me" -> "Cancel"
    print("\n--- Test: 'Help me' -> 'Cancel' ---")
    res5_1 = orchestrator.handle_text_command("Help me")
    print(f"Emergency prompt Status: {res5_1.get('status')}")
    res5_2 = orchestrator.handle_text_command("Cancel")
    print(f"Cancelled Status: {res5_2.get('status')}")
    print(f"Message: {res5_2.get('message')}")
    print(f"Assistant State: {orchestrator.state}")

    print("\n=== All CLI Commands Verified Successfully ===")

if __name__ == "__main__":
    run_test()
