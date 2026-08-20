# assistant_cli.py
"""
SafeVision AI — Standalone Multilingual Voice Assistant CLI Entrypoint.
Supports English (en-IN), Hindi (hi-IN), and Marathi (mr-IN).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from voice.orchestrator import SafeVisionOrchestrator
from voice.output_manager import SpeechPriority
from multilingual.language_config import SupportedLanguage, normalize_language
from multilingual.response_localizer import ResponseLocalizer


def run_assistant():
    print("==================================================")
    print("     SafeVision AI — Multilingual Voice Assistant  ")
    print("==================================================")
    print("Supported Languages: English (en-IN) | हिन्दी (hi-IN) | मराठी (mr-IN)")
    print("\nSample Voice Commands:")
    print("  • English : 'Navigate to Nagpur Station' | 'Where am I?' | 'Describe surroundings' | 'Emergency' | 'Use English'")
    print("  • हिन्दी   : 'नागपुर स्टेशन का रास्ता बताओ' | 'मैं कहाँ हूँ?' | 'आसपास का बताओ' | 'मदद करो' | 'हिंदी में बोलो'")
    print("  • मराठी    : 'नागपूर स्टेशन कडे चला' | 'मी कुठे आहे?' | 'आसपासचे वर्णन करा' | 'मदत करा' | 'मराठीत बोला'")
    print("  • Controls : 'Repeat' / 'दोहराओ' / 'पुन्हा सांगा' | 'Stop' / 'रुको' / 'थांबा'")
    print("  • Type 'quit' or 'exit' to exit.")
    print("==================================================\n")

    orchestrator = SafeVisionOrchestrator(default_language=SupportedLanguage.ENGLISH)
    welcome_msg = ResponseLocalizer.localize("welcome", orchestrator.current_language)
    orchestrator.out_mgr.speak(welcome_msg, priority=SpeechPriority.GENERAL_INFO)

    while True:
        try:
            current_lang = orchestrator.current_language
            print(f"\n[Assistant ({current_lang.value})] Listening for voice command (or type below)...")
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
                goodbye_msg = ResponseLocalizer.localize("goodbye", orchestrator.current_language)
                orchestrator.out_mgr.speak(goodbye_msg, priority=SpeechPriority.GENERAL_INFO)
                print("[Assistant] Session ended.")
                break

            print(f"[User Input] '{user_text}'")
            result = orchestrator.handle_text_command(user_text, language=detected_lang)
            print(f"[Assistant Status] {result.get('status')}: {result.get('message', '')}")

        except (KeyboardInterrupt, EOFError):
            print("\n[Assistant] Exiting...")
            break
        except Exception as e:
            print(f"[Assistant Error] {e}")


if __name__ == "__main__":
    run_assistant()
