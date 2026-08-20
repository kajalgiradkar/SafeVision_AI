# scratch/test_cli_workflow.py
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from voice.orchestrator import SafeVisionOrchestrator
from multilingual.language_config import SupportedLanguage

def test_cli():
    print("Testing Assistant Workflows directly:")
    orchestrator = SafeVisionOrchestrator(default_language=SupportedLanguage.ENGLISH)
    
    test_inputs = [
        "Main kahan hun",
        "Madad karo",
        "confirm",
        "Mi kuthe aahe",
        "Madat kara",
        "cancel",
        "Mujhe Amravati Railway Station le chalo",
        "Mala Nagpur Railway Station kade chala",
    ]
    
    for inp in test_inputs:
        print(f"\n---> User Input: '{inp}'")
        res = orchestrator.handle_text_command(inp)
        print(f"Status: {res.get('status')}")
        print(f"Message: {res.get('message')}")
        if "destination" in res:
            print(f"Destination: {res.get('destination')}")

if __name__ == "__main__":
    test_cli()
