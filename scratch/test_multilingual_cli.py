# scratch/test_multilingual_cli.py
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
    print("=== Testing Multilingual CLI Commands ===")
    mock_tts = MagicMock()
    out_mgr = VoiceOutputManager(tts_engine=mock_tts)

    # 1. Hindi test
    print("\n--- Hindi Test ---")
    orchestrator_hi = SafeVisionOrchestrator(output_manager=out_mgr, default_language=SupportedLanguage.HINDI)
    res_hi_loc = orchestrator_hi.handle_text_command("मैं कहाँ हूँ?")
    print(f"Hindi Location Message: {res_hi_loc.get('message')}")

    res_hi_sos = orchestrator_hi.handle_text_command("मदद करो")
    print(f"Hindi SOS Prompt: {res_hi_sos.get('message')}")

    res_hi_conf = orchestrator_hi.handle_text_command("पुष्टि करें")
    print(f"Hindi Confirm Message: {res_hi_conf.get('message')}")

    # 2. Marathi test
    print("\n--- Marathi Test ---")
    orchestrator_mr = SafeVisionOrchestrator(output_manager=out_mgr, default_language=SupportedLanguage.MARATHI)
    res_mr_loc = orchestrator_mr.handle_text_command("मी कुठे आहे?")
    print(f"Marathi Location Message: {res_mr_loc.get('message')}")

    res_mr_sos = orchestrator_mr.handle_text_command("मदत करा")
    print(f"Marathi SOS Prompt: {res_mr_sos.get('message')}")

    res_mr_canc = orchestrator_mr.handle_text_command("रद्द करा")
    print(f"Marathi Cancel Message: {res_mr_canc.get('message')}")

    # 3. Location command "my current location"
    print("\n--- 'my current location' Command Test ---")
    res_my_loc = orchestrator_hi.handle_text_command("my current location")
    print(f"Location status: {res_my_loc.get('status')}")

    print("\n=== Multilingual CLI Verification Complete ===")

if __name__ == "__main__":
    run_test()
