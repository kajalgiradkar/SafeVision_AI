# scratch/test_parser.py
import re
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from typing import Optional
from enum import Enum
from pydantic import BaseModel

class SupportedLanguage(str, Enum):
    ENGLISH = "en-IN"
    HINDI = "hi-IN"
    MARATHI = "mr-IN"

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

class LanguageDetector:
    MARATHI_DEVANAGARI = [
        r"मराठी", r"आहे", r"आहेत", r"करा", r"सांगा", r"कुठे", r"थांबा", r"धोका",
        r"वाचवा", r"रस्ता", r"मार्ग", r"बोला", r"नाही", r"होय", r"हो", r"माझे", r"माझी", r"माझा",
        r"कसे", r"कशी", r"पहा", r"दाखवा", r"चालू", r"कडे", r"घेऊन", r"चला", r"पुन्हा", r"परत", r"पुढे",
        r"समोर", r"वर्णन", r"आणीबाणी", r"पुष्टी", r"रद्द", r"पाठवा", r"नको", r"मला", r"मी"
    ]

    HINDI_DEVANAGARI = [
        r"हिंदी", r"हिन्दी", r"है", r"हैं", r"हूँ", r"हूं", r"करो", r"करें", r"करिए", r"बताओ",
        r"बताइए", r"कहाँ", r"कहा", r"किधर", r"रुको", r"रुक", r"खतरा", r"बचाओ", r"रास्ता", r"मार्ग",
        r"नहीं", r"ना", r"हाँ", r"हां", r"मेरा", r"मेरी", r"मेरे", r"मुझे", r"मुझको", r"हम",
        r"देखो", r"दिखाओ", r"दिख", r"शुरू", r"चलो", r"चलें", r"चलिए", r"जाओ", r"दोहराओ", r"दोबारा", r"आसपास",
        r"आगे", r"सामने", r"आपातकाल", r"पुष्टि", r"रद्द", r"भेजो", r"भेज"
    ]

    HINDI_ROMAN = [
        r"\bhindi\b", r"\bmadad\b", r"\bbachao\b", r"\bbachaoo\b", r"\bkahan\b", r"\bkaha\b",
        r"\bkahin\b", r"\bkidhar\b", r"\bbatao\b", r"\bbataiye\b", r"\bruko\b", r"\bruk\b",
        r"\bkhatra\b", r"\bmeri\b", r"\bmera\b", r"\bmere\b", r"\bmain\b", r"\bmai\b",
        r"\bmujhe\b", r"\bmujhko\b", r"\bhum\b", r"\bham\b", r"\bhamara\b", r"\bhai\b",
        r"\bhain\b", r"\bhun\b", r"\bhoon\b", r"\bhu\b", r"\bkya\b", r"\bkaun\b",
        r"\bkaise\b", r"\bkaro\b", r"\bkaren\b", r"\bkariye\b", r"\bkare\b", r"\bchalo\b",
        r"\bchaliye\b", r"\bjao\b", r"\bjaiye\b", r"\bbhejo\b", r"\bbhej\b", r"\bdobara\b",
        r"\bphir\b", r"\bphirse\b", r"\bwapas\b", r"\bvapas\b", r"\baaspass\b", r"\baaspas\b",
        r"\baage\b", r"\bsamne\b", r"\bdekho\b", r"\bdekh\b", r"\bdikh\b", r"\braha\b",
        r"\brahi\b", r"\brahe\b", r"\bshuru\b", r"\baapatkal\b", r"\baapat\b", r"\bhaan\b",
        r"\bbolo\b"
    ]

    MARATHI_ROMAN = [
        r"\bmarathi\b", r"\bmarathit\b", r"\bmadat\b", r"\bvachva\b", r"\bvachwa\b", r"\bbachva\b",
        r"\bkuthe\b", r"\bkothe\b", r"\baahe\b", r"\bahe\b", r"\baahet\b", r"\bahet\b",
        r"\bsanga\b", r"\bsang\b", r"\bthamba\b", r"\bthamb\b", r"\bthambva\b", r"\bdhoka\b",
        r"\bmajhi\b", r"\bmazi\b", r"\bmaje\b", r"\bmajhe\b", r"\bmaze\b", r"\bamche\b",
        r"\bmala\b", r"\bmi\b", r"\bmee\b", r"\baamhi\b", r"\bkay\b", r"\bkahi\b",
        r"\bkase\b", r"\bkashi\b", r"\bkara\b", r"\bkarava\b", r"\bkarave\b", r"\bchala\b",
        r"\bkade\b", r"\bkadhe\b", r"\bgheun\b", r"\bdakhva\b", r"\bdakhav\b", r"\bdakhwa\b",
        r"\bparat\b", r"\bpunha\b", r"\bpudhe\b", r"\bpudhey\b", r"\bsamor\b", r"\baanibani\b",
        r"\banibani\b", r"\bpushti\b", r"\bradda\b", r"\bhoy\b", r"\bnako\b", r"\bpathva\b",
        r"\bpathwa\b", r"\bmhanalat\b"
    ]

    HINDI_PHONETIC = HINDI_ROMAN
    MARATHI_PHONETIC = MARATHI_ROMAN

    @classmethod
    def detect(cls, text: Optional[str], default: SupportedLanguage = SupportedLanguage.ENGLISH) -> SupportedLanguage:
        if not text or not text.strip():
            return default

        clean = text.strip()
        devanagari_chars = re.findall(r"[\u0900-\u097F]", clean)
        if len(devanagari_chars) > 0:
            clean_lower = clean.lower()
            marathi_score = sum(1 for pat in cls.MARATHI_DEVANAGARI if re.search(pat, clean_lower))
            hindi_score = sum(1 for pat in cls.HINDI_DEVANAGARI if re.search(pat, clean_lower))

            if marathi_score > hindi_score:
                return SupportedLanguage.MARATHI
            elif hindi_score > marathi_score:
                return SupportedLanguage.HINDI

            if "मराठी" in clean:
                return SupportedLanguage.MARATHI
            if "हिंदी" in clean or "हिन्दी" in clean:
                return SupportedLanguage.HINDI

            return SupportedLanguage.HINDI

        clean_lower = clean.lower()
        clean_lower = re.sub(r"[?!.,:;\"\'`~@#$%^&*()_+=/\\|<>{}[\]]", " ", clean_lower)
        clean_lower = f" {clean_lower} "

        marathi_score = sum(1 for pat in cls.MARATHI_ROMAN if re.search(pat, clean_lower))
        hindi_score = sum(1 for pat in cls.HINDI_ROMAN if re.search(pat, clean_lower))

        if marathi_score > hindi_score and marathi_score > 0:
            return SupportedLanguage.MARATHI
        elif hindi_score > marathi_score and hindi_score > 0:
            return SupportedLanguage.HINDI
        elif marathi_score > 0 and marathi_score == hindi_score:
            return default if default in (SupportedLanguage.HINDI, SupportedLanguage.MARATHI) else SupportedLanguage.HINDI

        return default

class VoiceCommandManager:
    def __init__(self, speech_input=None, default_language: SupportedLanguage = SupportedLanguage.ENGLISH):
        self.speech_input = speech_input
        self.current_language: SupportedLanguage = default_language

    def set_language(self, language: SupportedLanguage):
        self.current_language = language

    def parse_command(self, text: Optional[str]) -> ParsedCommand:
        if not text or not text.strip():
            return ParsedCommand(
                command_type=CommandType.UNKNOWN,
                raw_text="",
                detected_language=self.current_language
            )

        detected_lang = LanguageDetector.detect(text, default=self.current_language)
        
        # Clean text preserving casing for destination extraction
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
            r"^पुष्टि\s+करें$", r"^पुष्टि\s+करो$", r"^पुष्टि$", r"^हाँ$", r"^हां$", r"^भेज\s+दो$", r"^भेजो$", r"^कन्फर्म$", r"^कन्फर्म\s+इमरजेंसी$", r"^कन्फर्म\s+करें$", r"^सही\s+है$", r"^ठीक\s+है$",
            r"^pushti\s+kare$", r"^pushti\s+karen$", r"^pushti\s+karo$", r"^pushti$", r"^pusti\s+karo$", r"^pusti\s+kare$", r"^haan$", r"^ha$", r"^bhejo$", r"^bhej\s+do$", r"^bhej$", r"^sahi\s+hai$", r"^theek\s+hai$", r"^ji\s+haan$", r"^kanfarm$",
            # Marathi (Devanagari & Roman)
            r"^पुष्टी\s+करा$", r"^पुष्टी$", r"^होय$", r"^हो$", r"^पाठवा$", r"^कन्फर्म\s+करा$", r"^बरोबर\s+आहे$",
            r"^pushti\s+kara$", r"^pusti\s+kara$", r"^hoy$", r"^pathva$", r"^pathwa$", r"^pathva\s+he$", r"^barobar$", r"^confirm\s+kara$", r"^kanfarm\s+kara$",
        ]
        for pattern in confirm_patterns:
            if re.search(pattern, clean_text):
                return ParsedCommand(command_type=CommandType.CONFIRM, raw_text=text, detected_language=detected_lang)

        # 3. Cancellation Commands
        cancel_patterns = [
            # English
            r"^cancel$", r"^cancel\s+emergency$", r"^no$", r"^nope$", r"^abort$", r"^nevermind$", r"^dont\s+send$", r"^stop\s+emergency$",
            # Hindi (Devanagari & Roman)
            r"^रद्द\s+करें$", r"^रद्द\s+करो$", r"^नहीं$", r"^ना$", r"^कैंसिल$", r"^मत\s+भेजो$", r"^रोक\s+दो$",
            r"^radd\s+kare$", r"^radd\s+karen$", r"^radd\s+karo$", r"^rad\s+karo$", r"^rad\s+kare$", r"^nahi$", r"^nahin$", r"^na$", r"^mat\s+bhejo$", r"^cancel\s+karo$", r"^rok\s+do$",
            # Marathi (Devanagari & Roman)
            r"^रद्द\s+करा$", r"^नाही$", r"^नको$", r"^कॅन्सल$", r"^थांबवा$", r"^पाठवू\s+नका$",
            r"^radda\s+kara$", r"^radd\s+kara$", r"^rad\s+kara$", r"^radda$", r"^nako$", r"^cancel\s+kara$", r"^thambva$", r"^pathvu\s+naka$",
        ]
        for pattern in cancel_patterns:
            if re.search(pattern, clean_text):
                return ParsedCommand(command_type=CommandType.CANCEL, raw_text=text, detected_language=detected_lang)

        # 4. Emergency Commands
        emergency_patterns = [
            # English
            r"\bemergency\b", r"\bhelp\s+me\b", r"\bsend\s+sos\b", r"\bsos\b", r"\bcall\s+for\s+help\b", r"\bdanger\b", r"\bmayday\b", r"\bi\s+need\s+help\b",
            # Hindi (Devanagari & Roman)
            r"(?:^|\s)(आपातकाल|मदद\s+करो|बचाओ|इमरजेंसी|खतरा|सहायता\s+करो|मेरी\s+मदद\s+करो|मुझे\s+मदद\s+चाहिए)(?:$|\s)",
            r"(?:^|\s)(madad\s+karo|madad|bachao|bachaoo|khatra|sahayata\s+karo|meri\s+madad\s+karo|mujhe\s+madad\s+chahiye|aapatkal|aapata\s+kaal)(?:$|\s)",
            # Marathi (Devanagari & Roman)
            r"(?:^|\s)(आणीबाणी|मदत\s+करा|वाचवा|इमर्जन्सी|धोका|मदत\s+हवी\s+आहे|मला\s+मदत\s+हवी\s+आहे)(?:$|\s)",
            r"(?:^|\s)(aanibani|anibani|madat\s+kara|madat|vachva|vachwa|bachva|dhoka|madat\s+havi\s+aahe|madat\s+havi\s+ahe|mala\s+madat\s+havi\s+aahe|mala\s+madat\s+havi\s+ahe|madat\s+pahije)(?:$|\s)",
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
                # If destination is empty or only whitespace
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

# Test suite runner
if __name__ == "__main__":
    mgr = VoiceCommandManager()
    
    test_cases = [
        # Hindi Devanagari
        ("मैं कहाँ हूँ?", CommandType.LOCATION, None, SupportedLanguage.HINDI),
        ("मदद करो", CommandType.EMERGENCY, None, SupportedLanguage.HINDI),
        ("आपातकाल", CommandType.EMERGENCY, None, SupportedLanguage.HINDI),
        ("पुष्टि करें", CommandType.CONFIRM, None, SupportedLanguage.HINDI),
        ("रद्द करें", CommandType.CANCEL, None, SupportedLanguage.HINDI),
        ("आसपास का बताओ", CommandType.SCENE_DESCRIPTION, None, SupportedLanguage.HINDI),
        ("आगे क्या है?", CommandType.SCENE_DESCRIPTION, None, SupportedLanguage.HINDI),
        ("रुको", CommandType.STOP, None, SupportedLanguage.HINDI),
        ("दोहराओ", CommandType.REPEAT, None, SupportedLanguage.HINDI),
        ("नागपुर स्टेशन का रास्ता बताओ", CommandType.NAVIGATION, "नागपुर स्टेशन", SupportedLanguage.HINDI),
        
        # Marathi Devanagari
        ("मी कुठे आहे?", CommandType.LOCATION, None, SupportedLanguage.MARATHI),
        ("मदत करा", CommandType.EMERGENCY, None, SupportedLanguage.MARATHI),
        ("आणीबाणी", CommandType.EMERGENCY, None, SupportedLanguage.MARATHI),
        ("पुष्टी करा", CommandType.CONFIRM, None, SupportedLanguage.MARATHI),
        ("रद्द करा", CommandType.CANCEL, None, SupportedLanguage.MARATHI),
        ("आसपासचे वर्णन करा", CommandType.SCENE_DESCRIPTION, None, SupportedLanguage.MARATHI),
        ("पुढे काय आहे?", CommandType.SCENE_DESCRIPTION, None, SupportedLanguage.MARATHI),
        ("थांबा", CommandType.STOP, None, SupportedLanguage.MARATHI),
        ("पुन्हा सांगा", CommandType.REPEAT, None, SupportedLanguage.MARATHI),
        ("नागपूर स्टेशन कडे चला", CommandType.NAVIGATION, "नागपूर स्टेशन", SupportedLanguage.MARATHI),
        
        # Hindi Roman
        ("main kahan hun", CommandType.LOCATION, None, SupportedLanguage.HINDI),
        ("main kaha hun", CommandType.LOCATION, None, SupportedLanguage.HINDI),
        ("meri location kya hai", CommandType.LOCATION, None, SupportedLanguage.HINDI),
        ("mujhe rasta batao", CommandType.NAVIGATION, None, SupportedLanguage.HINDI),
        ("nagpur station ka rasta batao", CommandType.NAVIGATION, "nagpur station", SupportedLanguage.HINDI),
        ("madad karo", CommandType.EMERGENCY, None, SupportedLanguage.HINDI),
        ("bachao", CommandType.EMERGENCY, None, SupportedLanguage.HINDI),
        ("emergency", CommandType.EMERGENCY, None, SupportedLanguage.ENGLISH),
        ("confirm", CommandType.CONFIRM, None, SupportedLanguage.ENGLISH),
        ("haan", CommandType.CONFIRM, None, SupportedLanguage.HINDI),
        ("bhejo", CommandType.CONFIRM, None, SupportedLanguage.HINDI),
        ("cancel", CommandType.CANCEL, None, SupportedLanguage.ENGLISH),
        ("nahi", CommandType.CANCEL, None, None), # Language can be default or Hindi
        ("ruko", CommandType.STOP, None, SupportedLanguage.HINDI),
        ("navigation band karo", CommandType.STOP, None, SupportedLanguage.HINDI),
        ("dobara bolo", CommandType.REPEAT, None, SupportedLanguage.HINDI),
        ("phir se bolo", CommandType.REPEAT, None, SupportedLanguage.HINDI),
        
        # Marathi Roman
        ("mi kuthe aahe", CommandType.LOCATION, None, SupportedLanguage.MARATHI),
        ("maje sthan kay aahe", CommandType.LOCATION, None, SupportedLanguage.MARATHI),
        ("majhi location kay aahe", CommandType.LOCATION, None, SupportedLanguage.MARATHI),
        ("mala rasta dakhva", CommandType.NAVIGATION, None, SupportedLanguage.MARATHI),
        ("nagpur station kade chala", CommandType.NAVIGATION, "nagpur station", SupportedLanguage.MARATHI),
        ("madat kara", CommandType.EMERGENCY, None, SupportedLanguage.MARATHI),
        ("vachva", CommandType.EMERGENCY, None, SupportedLanguage.MARATHI),
        ("aanibani", CommandType.EMERGENCY, None, SupportedLanguage.MARATHI),
        ("pushti kara", CommandType.CONFIRM, None, SupportedLanguage.MARATHI),
        ("hoy", CommandType.CONFIRM, None, SupportedLanguage.MARATHI),
        ("pathva", CommandType.CONFIRM, None, SupportedLanguage.MARATHI),
        ("radda kara", CommandType.CANCEL, None, SupportedLanguage.MARATHI),
        ("thamba", CommandType.STOP, None, SupportedLanguage.MARATHI),
        ("punha sanga", CommandType.REPEAT, None, SupportedLanguage.MARATHI),
        ("parat bola", CommandType.REPEAT, None, SupportedLanguage.MARATHI),
        
        # Specific Navigation Case Extractions
        ("mujhe Amravati Railway Station le chalo", CommandType.NAVIGATION, "Amravati Railway Station", SupportedLanguage.HINDI),
        ("Mala Nagpur Railway Station kade chala", CommandType.NAVIGATION, "Nagpur Railway Station", SupportedLanguage.MARATHI),
        ("Navigate to Nagpur Railway Station", CommandType.NAVIGATION, "Nagpur Railway Station", SupportedLanguage.ENGLISH),
        ("Take me to City Hospital", CommandType.NAVIGATION, "City Hospital", SupportedLanguage.ENGLISH),
    ]
    
    passed = 0
    failed = 0
    for phrase, exp_type, exp_dest, exp_lang in test_cases:
        res = mgr.parse_command(phrase)
        errors = []
        if res.command_type != exp_type:
            errors.append(f"Type: expected {exp_type}, got {res.command_type}")
        if exp_dest is not None and res.destination != exp_dest:
            errors.append(f"Dest: expected '{exp_dest}', got '{res.destination}'")
        if exp_lang is not None and res.detected_language != exp_lang:
            errors.append(f"Lang: expected {exp_lang}, got {res.detected_language}")
        
        if errors:
            print(f"FAILED: '{phrase}' -> {', '.join(errors)}")
            failed += 1
        else:
            print(f"PASSED: '{phrase}' -> {res.command_type.value}, dest='{res.destination}', lang={res.detected_language.value}")
            passed += 1
            
    print(f"\nTotal: {passed} passed, {failed} failed")
