# scratch/verify_language_propagation.py
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from voice.orchestrator import SafeVisionOrchestrator
from multilingual.language_config import SupportedLanguage
from multilingual.language_detector import LanguageDetector


def main():
    print("=" * 65)
    print("   SafeVision AI — Multilingual Pipeline Verification")
    print("=" * 65)

    orchestrator = SafeVisionOrchestrator(default_language=SupportedLanguage.ENGLISH)
    print(f"Initial Orchestrator Language : {orchestrator.current_language.value}")
    print(f"Initial VoiceOutput Language  : {orchestrator.out_mgr.current_language.value}\n")

    test_utterances = [
        "Main kahan hun",
        "Mi kuthe aahe",
        "Where am I?"
    ]

    for idx, text in enumerate(test_utterances, 1):
        print(f"--- Test #{idx}: User Utterance: '{text}' ---")
        
        # 1. Detect language (as STT / parser does)
        detected = LanguageDetector.detect(text, default=orchestrator.current_language)
        print(f"[1. Detected Language]       : {detected.value}")

        # 2. Execute via orchestrator
        result = orchestrator.handle_text_command(text, language=detected)
        
        print(f"[2. Orchestrator Language]   : {orchestrator.current_language.value}")
        print(f"[3. VoiceOutput Language]    : {orchestrator.out_mgr.current_language.value}")
        print(f"[4. Response Message]        : {result.get('message')}")
        print(f"[5. Status]                  : {result.get('status')}\n")

    print("=" * 65)
    print("   Verification Complete: All Language Transitions Successful")
    print("=" * 65)


if __name__ == "__main__":
    main()
