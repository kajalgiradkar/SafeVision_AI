# scratch/test_cli_commands.py
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAV_DIR = ROOT / "AI Accessibility + Safe Path Recomendation"
for p in (str(ROOT), str(NAV_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from voice.orchestrator import SafeVisionOrchestrator, AssistantState
from multilingual.language_config import SupportedLanguage

def run_test():
    print("=== Testing Assistant Commands ===")
    orchestrator = SafeVisionOrchestrator(default_language=SupportedLanguage.ENGLISH)

    # 1. Test "Where am I?"
    print("\n--- Test: 'Where am I?' ---")
    res1 = orchestrator.handle_text_command("Where am I?")
    print(f"Status: {res1.get('status')}")
    print(f"Message: {res1.get('message')}")
    print(f"Location info: {res1.get('location')}")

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
    print(f"Dispatched Log: {res4.get('event', {}).get('dispatch_log')}")

    # 5. Test "Help me" -> "Cancel"
    print("\n--- Test: 'Help me' -> 'Cancel' ---")
    res5_1 = orchestrator.handle_text_command("Help me")
    print(f"Emergency prompt Status: {res5_1.get('status')}")
    res5_2 = orchestrator.handle_text_command("Cancel")
    print(f"Cancelled Status: {res5_2.get('status')}")
    print(f"Message: {res5_2.get('message')}")
    print(f"Assistant State: {orchestrator.state}")

    print("\n=== All CLI Commands Tested Successfully ===")

if __name__ == "__main__":
    run_test()
