# voice/command_manager.py
import re
import sys
from enum import Enum
from pathlib import Path
from typing import Optional
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
NAV_DIR = ROOT / "AI Accessibility + Safe Path Recomendation"
for p in (str(ROOT), str(NAV_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from multilingual.language_config import SupportedLanguage, normalize_language
from multilingual.language_detector import LanguageDetector


class CommandType(str, Enum):
    NAVIGATION = "NAVIGATION"
    SCENE_DESCRIPTION = "SCENE_DESCRIPTION"
    LOCATION = "LOCATION"
    REPEAT = "REPEAT"
    STOP = "STOP"
    EMERGENCY = "EMERGENCY"
    CONFIRM = "CONFIRM"
    CANCEL = "CANCEL"
    LANGUAGE_SWITCH = "LANGUAGE_SWITCH"
    UNKNOWN = "UNKNOWN"


class ParsedCommand(BaseModel):
    command_type: CommandType
    raw_text: str
    destination: Optional[str] = None
    target_language: Optional[SupportedLanguage] = None
    detected_language: Optional[SupportedLanguage] = None
    confidence: float = 1.0


class VoiceCommandManager:
    def __init__(self, speech_input=None, default_language: SupportedLanguage = SupportedLanguage.ENGLISH):
        self.speech_input = speech_input
        self.current_language: SupportedLanguage = default_language

    def set_language(self, language: SupportedLanguage):
        self.current_language = language

    def _get_listener(self):
        if self.speech_input is not None:
            return self.speech_input
        try:
            from multilingual.multilingual_stt import MultilingualSTT
            self.speech_input = MultilingualSTT(default_language=self.current_language)
            return self.speech_input
        except Exception:
            try:
                from speech.speech_input import SpeechInput
                self.speech_input = SpeechInput()
                return self.speech_input
            except Exception as exc:
                print(f"[VoiceCommandManager] Speech recognition unavailable: {exc}")
                return None

    def listen(self, prompt: Optional[str] = None, max_attempts: int = 2) -> tuple[Optional[str], Optional[SupportedLanguage]]:
        """Capture microphone audio and transcribe into text and detected language."""
        listener = self._get_listener()
        if listener is None:
            return None, self.current_language
        try:
            if hasattr(listener, "listen"):
                import inspect
                sig = inspect.signature(listener.listen)
                if "language" in sig.parameters:
                    text, detected_lang = listener.listen(prompt=prompt, language=self.current_language, max_attempts=max_attempts)
                    if detected_lang:
                        self.current_language = detected_lang
                    return text, detected_lang
                else:
                    text = listener.listen(prompt=prompt, max_attempts=max_attempts)
                    detected_lang = LanguageDetector.detect(text, default=self.current_language) if text else self.current_language
                    if detected_lang:
                        self.current_language = detected_lang
                    return text, detected_lang
        except Exception as exc:
            print(f"[VoiceCommandManager] Listen error: {exc}")
            return None, self.current_language
        return None, self.current_language

    def parse_command(self, text: Optional[str]) -> ParsedCommand:
        """Parse and classify user text in English, Hindi, or Marathi into a structured ParsedCommand."""
        if not text or not text.strip():
            return ParsedCommand(
                command_type=CommandType.UNKNOWN,
                raw_text="",
                detected_language=self.current_language
            )

        detected_lang = LanguageDetector.detect(text, default=self.current_language)

        # Normalize text while preserving original casing for destination extraction
        clean_cased = re.sub(r"[?!.,:;\"\'`~@#$%^&*()_+=/\\|<>{}[\]]", " ", text.strip())
        clean_cased = " ".join(clean_cased.split())
        clean_text = clean_cased.lower()

        # 1. Language Switching Commands
        lang_switch_map = [
            # English
            (r"\b(use english|change language to english|switch to english|english|speak in english|english me bolo|english madhe bola)\b", SupportedLanguage.ENGLISH),
            # Hindi
            (r"(?:^|\s)(हिंदी में बोलो|हिन्दी में बोलो|हिंदी भाषा चुनो|हिंदी का प्रयोग करो|हिंदी|switch to hindi|use hindi|hindi me bolo|hindi mein bolo|hindi bhasha chuno|speak in hindi)(?:$|\s)", SupportedLanguage.HINDI),
            # Marathi
            (r"(?:^|\s)(मराठीत बोला|मराठी भाषा निवडा|मराठी वापरा|मराठी|switch to marathi|use marathi|marathit bola|marathi madhe bola|marathi bhasha nivda|marathi vapra|speak in marathi)(?:$|\s)", SupportedLanguage.MARATHI),
        ]
        for pattern, target_lang in lang_switch_map:
            if re.search(pattern, clean_text):
                return ParsedCommand(
                    command_type=CommandType.LANGUAGE_SWITCH,
                    raw_text=text,
                    target_language=target_lang,
                    detected_language=detected_lang
                )

        # 2. Confirmation Commands
        confirm_patterns = [
            # English
            r"^confirm$", r"^confirm\s+emergency$", r"^yes$", r"^yeah$", r"^yup$", r"^send\s+it$", r"^do\s+it$", r"^sure$", r"^affirmative$", r"^correct$", r"^send$",
            # Hindi (Devanagari & Roman)
            r"^पुष्टि\s+करें$", r"^पुष्टि\s+करो$", r"^पुष्टि\s+कर$", r"^पुष्टि\s+करे$", r"^पुष्टि$",
            r"^हाँ$", r"^हां$", r"^भेज\s+दो$", r"^भेजो$", r"^भेज$",
            r"^कन्फर्म$", r"^कन्फर्म\s+इमरजेंसी$", r"^कन्फर्म\s+करें$", r"^कन्फर्म\s+करो$", r"^कन्फर्म\s+कर$", r"^सही\s+है$", r"^ठीक\s+है$",
            r"^pushti\s+kare$", r"^pushti\s+karen$", r"^pushti\s+karo$", r"^pushti\s+kar$", r"^pushti$",
            r"^pusti\s+karo$", r"^pusti\s+kare$", r"^pusti\s+kar$", r"^pusti$",
            r"^haan$", r"^ha$", r"^bhejo$", r"^bhej\s+do$", r"^bhej$", r"^sahi\s+hai$", r"^theek\s+hai$", r"^ji\s+haan$", r"^kanfarm$",
            # Marathi (Devanagari & Roman)
            r"^पुष्टी\s+करा$", r"^पुष्टी\s+कर$", r"^पुष्टी$",
            r"^पुष्टि\s+करा$", r"^पुष्टि\s+कर$",
            r"^होय$", r"^हो$", r"^पाठवा$", r"^कन्फर्म\s+करा$", r"^बरोबर\s+आहे$",
            r"^pushti\s+kara$", r"^pushti\s+kar$", r"^pusti\s+kara$", r"^pusti\s+kar$", r"^hoy$", r"^pathva$", r"^pathwa$", r"^pathva\s+he$", r"^barobar$", r"^confirm\s+kara$", r"^kanfarm\s+kara$",
        ]
        for pattern in confirm_patterns:
            if re.search(pattern, clean_text):
                return ParsedCommand(command_type=CommandType.CONFIRM, raw_text=text, detected_language=detected_lang)

        # 3. Cancellation Commands
        cancel_patterns = [
            # English
            r"^cancel$", r"^cancel\s+emergency$", r"^no$", r"^nope$", r"^abort$", r"^nevermind$", r"^dont\s+send$", r"^stop\s+emergency$",
            # Hindi (Devanagari & Roman)
            r"^रद्द\s+करें$", r"^रद्द\s+करो$", r"^रद्द\s+कर$", r"^रद्द\s+करे$", r"^रद्द$",
            r"^नहीं$", r"^ना$", r"^कैंसिल$", r"^मत\s+भेजो$", r"^रोक\s+दो$",
            r"^radd\s+kare$", r"^radd\s+karen$", r"^radd\s+karo$", r"^radd\s+kar$", r"^radd$",
            r"^rad\s+karo$", r"^rad\s+kare$", r"^rad\s+kar$", r"^rad$",
            r"^nahi$", r"^nahin$", r"^na$", r"^mat\s+bhejo$", r"^cancel\s+karo$", r"^rok\s+do$",
            # Marathi (Devanagari & Roman)
            r"^रद्द\s+करा$", r"^रद्द\s+कर$", r"^नाही$", r"^नको$", r"^कॅन्सल$", r"^थांबवा$", r"^पाठवू\s+नका$",
            r"^radda\s+kara$", r"^radda\s+kar$", r"^radd\s+kara$", r"^radd\s+kar$", r"^rad\s+kara$", r"^rad\s+kar$", r"^radda$", r"^nako$", r"^cancel\s+kara$", r"^thambva$", r"^pathvu\s+naka$",
        ]
        for pattern in cancel_patterns:
            if re.search(pattern, clean_text):
                return ParsedCommand(command_type=CommandType.CANCEL, raw_text=text, detected_language=detected_lang)

        # 4. Emergency Commands
        emergency_patterns = [
            # English
            r"\bemergency\b", r"\bhelp\s+me\b", r"\bsend\s+sos\b", r"\bsos\b", r"\bcall\s+for\s+help\b", r"\bdanger\b", r"\bmayday\b", r"\bi\s+need\s+help\b",
            # Hindi (Devanagari & Roman)
            r"(?:^|\s)(आपातकाल|मदद\s+(?:करो|कर|करें|करे)|मदद|बचाओ|इमरजेंसी|खतरा|सहायता\s+(?:करो|कर|करें|करे)|सहायता|मेरी\s+मदद\s+(?:करो|कर|करें|करे)|मुझे\s+मदद\s+चाहिए)(?:$|\s)",
            r"(?:^|\s)(madad\s+(?:karo|kar|kare|karen)|madad|bachao|bachaoo|khatra|sahayata\s+(?:karo|kar|kare|karen)|meri\s+madad\s+(?:karo|kar|kare|karen)|mujhe\s+madad\s+chahiye|aapatkal|aapata\s+kaal)(?:$|\s)",
            # Marathi (Devanagari & Roman)
            r"(?:^|\s)(आणीबाणी|मदत\s+(?:करा|कर)|मदत|वाचवा|इमर्जन्सी|धोका|मदत\s+हवी\s+आहे|मला\s+मदत\s+हवी\s+आहे)(?:$|\s)",
            r"(?:^|\s)(aanibani|anibani|madat\s+(?:kara|kar)|madat|vachva|vachwa|bachva|dhoka|madat\s+havi\s+aahe|madat\s+havi\s+ahe|mala\s+madat\s+havi\s+aahe|mala\s+madat\s+havi\s+ahe|madat\s+pahije)(?:$|\s)",
        ]
        for pattern in emergency_patterns:
            if re.search(pattern, clean_text):
                return ParsedCommand(command_type=CommandType.EMERGENCY, raw_text=text, detected_language=detected_lang)

        # 5. Stop Navigation Commands
        stop_patterns = [
            # English
            r"^stop$", r"^stop\s+navigation$", r"^cancel\s+navigation$", r"^end\s+navigation$", r"^quit\s+navigation$", r"^halt$",
            # Hindi (Devanagari & Roman)
            r"^रुको$", r"^नेविगेशन\s+बंद\s+करो$", r"^बंद\s+करो$", r"^रुक\s+जाओ$", r"^नेविगेशन\s+रोको$",
            r"^ruko$", r"^ruk\s+jao$", r"^navigation\s+band\s+karo$", r"^band\s+karo$", r"^navigation\s+roko$", r"^rok\s+do$",
            # Marathi (Devanagari & Roman)
            r"^थांबा$", r"^नेव्हिगेशन\s+थांबवा$", r"^नेव्हिगेशन\s+बंद\s+करा$", r"^बंद\s+करा$", r"^थांब$",
            r"^thamba$", r"^thamb$", r"^navigation\s+thambva$", r"^navigation\s+band\s+kara$", r"^nevigation\s+thambva$", r"^nevigeshon\s+thambva$",
        ]
        for pattern in stop_patterns:
            if re.search(pattern, clean_text):
                return ParsedCommand(command_type=CommandType.STOP, raw_text=text, detected_language=detected_lang)

        # 6. Repeat Commands
        repeat_patterns = [
            # English
            r"^repeat$", r"^say\s+again$", r"^what\s+did\s+you\s+say$", r"^repeat\s+that$", r"^pardon$", r"^again$", r"^speak\s+again$",
            # Hindi (Devanagari & Roman)
            r"^दोहराओ$", r"^फिर\s+से\s+बोलो$", r"^वापस\s+बताओ$", r"^क्या\s+कहा$", r"^दोबारा\s+बोलो$", r"^फिरसे\s+बोलो$",
            r"^dohrao$", r"^dohraao$", r"^phir\s+se\s+bolo$", r"^phirse\s+bolo$", r"^dobara\s+bolo$", r"^wapas\s+batao$", r"^vapas\s+batao$", r"^kya\s+kaha$", r"^phir\s+bolo$",
            # Marathi (Devanagari & Roman)
            r"^पुन्हा\s+सांगा$", r"^परत\s+बोला$", r"^पुन्हा\s+बोला$", r"^काय\s+म्हणालात$", r"^पुन्हा\s+सांगा\s+मला$",
            r"^punha\s+sanga$", r"^parat\s+bola$", r"^punha\s+bola$", r"^kay\s+mhanalat$", r"^parat\s+sanga$", r"^punha\s+sang$",
        ]
        for pattern in repeat_patterns:
            if re.search(pattern, clean_text):
                return ParsedCommand(command_type=CommandType.REPEAT, raw_text=text, detected_language=detected_lang)

        # 7. Location Inquiries
        location_patterns = [
            # English
            r"where\s+am\s+i", r"what\s+is\s+my\s+location", r"my\s+current\s+location", r"current\s+location", r"my\s+location", r"^location$", r"where\s+am\s+i\s+right\s+now", r"tell\s+me\s+my\s+location",
            # Hindi (Devanagari & Roman)
            r"मैं\s+कहाँ\s+हूँ", r"मैं\s+कहा\s+हूँ", r"मेरी\s+लोकेशन\s+क्या\s+है", r"स्थान\s+बताओ", r"वर्तमान\s+स्थान", r"मेरा\s+स्थान", r"मैं\s+किधर\s+हूँ", r"मेरी\s+जगह\s+बताओ",
            r"main\s+kahan\s+hun", r"main\s+kahan\s+hoon", r"main\s+kaha\s+hun", r"main\s+kaha\s+hoon", r"mai\s+kahan\s+hun", r"mai\s+kaha\s+hun",
            r"meri\s+location\s+kya\s+hai", r"mera\s+location\s+kya\s+hai", r"sthan\s+batao", r"vartaman\s+sthan", r"mera\s+sthan", r"meri\s+sthiti\s+kya\s+hai", r"meri\s+jagah\s+kya\s+hai", r"main\s+kidhar\s+hun", r"kahan\s+hun\s+main", r"kaha\s+hu\s+main", r"kahan\s+hu", r"kaha\s+hun",
            # Marathi (Devanagari & Roman)
            r"मी\s+कुठे\s+आहे", r"माझे\s+स्थान\s+काय\s+आहे", r"माझी\s+जागा\s+सांगा", r"सध्याचे\s+स्थान", r"माझे\s+स्थान", r"माझी\s+लोकेशन\s+काय\s+आहे",
            r"mi\s+kuthe\s+aahe", r"mi\s+kuthe\s+ahe", r"mee\s+kuthe\s+aahe", r"mee\s+kuthe\s+ahe", r"maje\s+sthan\s+kay\s+aahe", r"maje\s+sthan\s+kay\s+ahe", r"majhe\s+sthan\s+kay\s+aahe", r"majhi\s+location\s+kay\s+aahe", r"majhi\s+location\s+kay\s+ahe", r"mazi\s+location\s+kay\s+aahe", r"mazi\s+location\s+kay\s+ahe", r"majhi\s+jaga\s+sanga", r"sadhyache\s+sthan", r"maje\s+sthan", r"kuthe\s+aahe\s+mi", r"kuthe\s+ahe\s+mee", r"sthan\s+sanga", r"sthan\s+kay\s+aahe", r"sthan\s+kay\s+ahe",
        ]
        for pattern in location_patterns:
            if re.search(pattern, clean_text):
                return ParsedCommand(command_type=CommandType.LOCATION, raw_text=text, detected_language=detected_lang)

        # 8. Scene Description Inquiries
        scene_patterns = [
            # English
            r"describe\s+surroundings", r"describe\s+the\s+surroundings", r"describe\s+scene", r"what\s+is\s+ahead", r"whats\s+ahead", r"what\s+do\s+you\s+see", r"look\s+around", r"what\s+is\s+in\s+front\s+of\s+me", r"detect\s+objects",
            # Hindi (Devanagari & Roman)
            r"आसपास\s+का\s+बताओ", r"आगे\s+क्या\s+है", r"क्या\s+दिख\s+रहा\s+है", r"आसपास\s+देखो", r"सामने\s+क्या\s+है", r"चारों\s+तरफ\s+देखो",
            r"aaspass\s+ka\s+batao", r"aas\s+pass\s+ka\s+batao", r"aaspas\s+ka\s+batao", r"aas\s+pas\s+ka\s+batao", r"aage\s+kya\s+hai", r"kya\s+dikh\s+raha\s+hai", r"aaspass\s+dekho", r"aaspas\s+dekho", r"samne\s+kya\s+hai", r"aage\s+kya\s+dikh\s+raha\s+hai", r"charo\s+taraf\s+dekho",
            # Marathi (Devanagari & Roman)
            r"आसपासचे\s+वर्णन\s+करा", r"पुढे\s+काय\s+आहे", r"काय\s+दिसत\s+आहे", r"आसपास\s+पहा", r"समोर\s+काय\s+आहे", r"आसपासचे\s+सांगा",
            r"aaspassche\s+varnan\s+kara", r"aaspasche\s+varnan\s+kara", r"aas\s+passche\s+varnan\s+kara", r"pudhe\s+kay\s+aahe", r"pudhe\s+kay\s+ahe", r"kay\s+disat\s+aahe", r"kay\s+disat\s+ahe", r"aaspass\s+paha", r"aaspas\s+paha", r"samor\s+kay\s+aahe", r"samor\s+kay\s+ahe", r"aaspass\s+che\s+sanga",
        ]
        for pattern in scene_patterns:
            if re.search(pattern, clean_text):
                return ParsedCommand(command_type=CommandType.SCENE_DESCRIPTION, raw_text=text, detected_language=detected_lang)

        # 9. Generic "start navigation" without inline destination
        generic_nav = [
            # English
            r"^start\s+navigation$", r"^begin\s+navigation$", r"^start\s+walking$", r"^navigate$",
            # Hindi (Devanagari & Roman)
            r"^नेविगेशन\s+शुरू\s+करें$", r"^नेविगेशन\s+शुरू\s+करो$", r"^रास्ता\s+बताओ$", r"^मार्ग\s+बताओ$", r"^मुझे\s+रास्ता\s+बताओ$", r"^मुझे\s+मार्ग\s+बताओ$",
            r"^navigation\s+shuru\s+karo$", r"^navigation\s+shuru\s+kare$", r"^navigation\s+shuru\s+karen$", r"^rasta\s+batao$", r"^mujhe\s+rasta\s+batao$", r"^raasta\s+batao$", r"^mujhe\s+raasta\s+batao$",
            # Marathi (Devanagari & Roman)
            r"^नेव्हिगेशन\s+सुरू\s+करा$", r"^नेव्हिगेशन\s+चालू\s+करा$", r"^रस्ता\s+दाखवा$", r"^मार्ग\s+दाखवा$", r"^मला\s+रस्ता\s+दाखवा$", r"^मला\s+मार्ग\s+दाखवा$",
            r"^navigation\s+suru\s+kara$", r"^navigation\s+chalu\s+kara$", r"^rasta\s+dakhva$", r"^rasta\s+dakhav$", r"^mala\s+rasta\s+dakhva$", r"^mala\s+rasta\s+dakhav$",
        ]
        for pattern in generic_nav:
            if re.search(pattern, clean_text):
                return ParsedCommand(
                    command_type=CommandType.NAVIGATION,
                    raw_text=text,
                    destination=None,
                    detected_language=detected_lang
                )

        # 10. Navigation Directives (with destination extraction)
        nav_patterns = [
            # English
            (r"^navigate\s+to\s+(.+)$", 1),
            (r"^take\s+me\s+to\s+(.+)$", 1),
            (r"^directions\s+to\s+(.+)$", 1),
            (r"^route\s+to\s+(.+)$", 1),
            (r"^go\s+to\s+(.+)$", 1),
            (r"^walk\s+to\s+(.+)$", 1),
            (r"^find\s+route\s+to\s+(.+)$", 1),
            (r"^start\s+navigation\s+to\s+(.+)$", 1),
            (r"^guide\s+me\s+to\s+(.+)$", 1),
            # Hindi Devanagari
            (r"^नेविगेट\s+करें\s+(.+)$", 1),
            (r"^नेविगेट\s+करो\s+(.+)$", 1),
            (r"^(?:मुझे\s+)?(.+?)\s+का\s+रास्ता\s+बताओ$", 1),
            (r"^(?:मुझे\s+)?(.+?)\s+का\s+मार्ग\s+बताओ$", 1),
            (r"^(?:मुझे\s+)?(.+?)\s+ले\s+चलो$", 1),
            (r"^(.+?)\s+जाओ$", 1),
            # Hindi Roman
            (r"^(?:mujhe\s+)?(.+?)\s+ka\s+rasta\s+batao$", 1),
            (r"^(?:mujhe\s+)?(.+?)\s+ka\s+raasta\s+batao$", 1),
            (r"^(?:mujhe\s+)?(.+?)\s+ka\s+marg\s+batao$", 1),
            (r"^(?:mujhe\s+)?(.+?)\s+le\s+chalo$", 1),
            (r"^navigate\s+karo\s+(.+)$", 1),
            (r"^navigate\s+karen\s+(.+)$", 1),
            (r"^(?:mujhe\s+)?(.+?)\s+chalo$", 1),
            (r"^(.+?)\s+jao$", 1),
            # Marathi Devanagari
            (r"^नेव्हिगेट\s+करा\s+(.+)$", 1),
            (r"^(?:मला\s+)?(.+?)\s+चा\s+रस्ता\s+दाखवा$", 1),
            (r"^(?:मला\s+)?(.+?)\s+चा\s+मार्ग\s+दाखवा$", 1),
            (r"^(?:मला\s+)?(.+?)(?:ला)?\s+घेऊन\s+चला$", 1),
            (r"^(?:मला\s+)?(.+?)\s+कडे\s+चला$", 1),
            (r"^(.+?)\s+जा$", 1),
            # Marathi Roman
            (r"^(?:mala\s+)?(.+?)\s+cha\s+rasta\s+dakhva$", 1),
            (r"^(?:mala\s+)?(.+?)\s+cha\s+rasta\s+dakhav$", 1),
            (r"^(?:mala\s+)?(.+?)\s+cha\s+marg\s+dakhva$", 1),
            (r"^(?:mala\s+)?(.+?)\s+kade\s+chala$", 1),
            (r"^(?:mala\s+)?(.+?)(?:la)?\s+gheun\s+chala$", 1),
            (r"^navigate\s+kara\s+(.+)$", 1),
            (r"^(.+?)\s+ja$", 1),
        ]
        for pattern, grp in nav_patterns:
            match = re.search(pattern, clean_cased, re.IGNORECASE)
            if match:
                dest = match.group(grp).strip()
                if not dest:
                    return ParsedCommand(
                        command_type=CommandType.NAVIGATION,
                        raw_text=text,
                        destination=None,
                        detected_language=detected_lang
                    )
                return ParsedCommand(
                    command_type=CommandType.NAVIGATION,
                    raw_text=text,
                    destination=dest,
                    detected_language=detected_lang
                )

        return ParsedCommand(
            command_type=CommandType.UNKNOWN,
            raw_text=text,
            detected_language=detected_lang
        )

    def recognize_and_parse(self, prompt: Optional[str] = None) -> ParsedCommand:
        """Listen from microphone and return parsed command."""
        listen_res = self.listen(prompt=prompt)
        if isinstance(listen_res, tuple):
            text, detected_lang = listen_res
        else:
            text, detected_lang = listen_res, self.current_language
        parsed = self.parse_command(text)
        if detected_lang:
            parsed.detected_language = detected_lang
        return parsed
