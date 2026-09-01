# multilingual/translations.py
from multilingual.language_config import SupportedLanguage

TRANSLATIONS = {
    # 1. Greetings & Prompts
    "welcome": {
        SupportedLanguage.ENGLISH: "Welcome to SafeVision AI. How can I help you?",
        SupportedLanguage.HINDI: "सेफविज़न एआई में आपका स्वागत है। मैं आपकी क्या मदद कर सकता हूँ?",
        SupportedLanguage.MARATHI: "सेफव्हिजन एआय मध्ये आपले स्वागत आहे. मी आपल्याला कशी मदत करू शकतो?",
    },
    "destination_prompt": {
        SupportedLanguage.ENGLISH: "Please tell me your destination.",
        SupportedLanguage.HINDI: "कृपया अपना गंतव्य स्थान बताएं।",
        SupportedLanguage.MARATHI: "कृपया आपले गंतव्य स्थान सांगा.",
    },
    "goodbye": {
        SupportedLanguage.ENGLISH: "Goodbye.",
        SupportedLanguage.HINDI: "अलविदा।",
        SupportedLanguage.MARATHI: "निरोप घेतो, धन्यवाद.",
    },
    "nothing_to_repeat": {
        SupportedLanguage.ENGLISH: "There is nothing to repeat.",
        SupportedLanguage.HINDI: "दोहराने के लिए कुछ नहीं है।",
        SupportedLanguage.MARATHI: "पुन्हा सांगण्यासाठी काहीही नाही.",
    },
    "unknown_command": {
        SupportedLanguage.ENGLISH: "Sorry, I did not understand that command. You can say navigate, where am I, describe surroundings, or emergency.",
        SupportedLanguage.HINDI: "क्षमा करें, मैं यह कमांड नहीं समझ पाया। आप 'नेविगेट करें', 'मैं कहाँ हूँ', 'आसपास का बताओ', या 'आपातकाल' कह सकते हैं।",
        SupportedLanguage.MARATHI: "क्षमस्व, मला ही आज्ञा समजली नाही. आपण 'नेव्हिगेट करा', 'मी कुठे आहे', 'आसपासचे वर्णन करा', किंवा 'आणीबाणी' म्हणू शकता.",
    },

    # 2. Emergency SOS
    "emergency_prompt": {
        SupportedLanguage.ENGLISH: "Emergency alert will be sent. Say confirm to continue, or cancel to abort.",
        SupportedLanguage.HINDI: "आपातकालीन चेतावनी भेजी जाएगी। जारी रखने के लिए 'पुष्टि करें' कहें, या रद्द करने के लिए 'रद्द करें' कहें।",
        SupportedLanguage.MARATHI: "आणीबाणी अलर्ट पाठवला जाईल. पुढे जाण्यासाठी 'पुष्टी करा' म्हणा, किंवा थांबवण्यासाठी 'रद्द करा' म्हणा.",
    },
    "emergency_activated": {
        SupportedLanguage.ENGLISH: "Emergency alert activated. Emergency contacts have been notified with your location.",
        SupportedLanguage.HINDI: "आपातकालीन अलर्ट सक्रिय हो गया है। आपके आपातकालीन संपर्कों को आपकी लोकेशन भेज दी गई है।",
        SupportedLanguage.MARATHI: "आणीबाणी अलर्ट सक्रिय झाला आहे. आपल्या संपर्कांना आपले स्थान पाठवले गेले आहे.",
    },
    "emergency_cancelled": {
        SupportedLanguage.ENGLISH: "Emergency alert cancelled.",
        SupportedLanguage.HINDI: "आपातकालीन अलर्ट रद्द कर दिया गया है।",
        SupportedLanguage.MARATHI: "आणीबाणी अलर्ट रद्द करण्यात आला आहे.",
    },

    # 3. Location
    "location_response": {
        SupportedLanguage.ENGLISH: "Your current location is {location}.",
        SupportedLanguage.HINDI: "आपकी वर्तमान लोकेशन {location} है।",
        SupportedLanguage.MARATHI: "आपले सध्याचे स्थान {location} आहे.",
    },
    "location_real_gps": {
        SupportedLanguage.ENGLISH: "Your current GPS location is {location}.",
        SupportedLanguage.HINDI: "आपकी वर्तमान जीपीएस लोकेशन {location} है।",
        SupportedLanguage.MARATHI: "आपले सध्याचे जीपीएस स्थान {location} आहे.",
    },
    "location_ip_geolocation": {
        SupportedLanguage.ENGLISH: "I could not access your GPS. Your approximate network location is {location}.",
        SupportedLanguage.HINDI: "जीपीएस उपलब्ध नहीं है। आपकी अनुमानित नेटवर्क लोकेशन {location} है।",
        SupportedLanguage.MARATHI: "जीपीएस उपलब्ध नाही. आपले अंदाजे नेटवर्क स्थान {location} आहे.",
    },
    "location_mock_gps": {
        SupportedLanguage.ENGLISH: "GPS is unavailable. Demo location is being used: {location}.",
        SupportedLanguage.HINDI: "जीपीएस उपलब्ध नहीं है। डेमो लोकेशन का उपयोग किया जा रहा है: {location}।",
        SupportedLanguage.MARATHI: "जीपीएस उपलब्ध नाही. डेमो स्थानाचा वापर केला जात आहे: {location}.",
    },
    "location_unavailable": {
        SupportedLanguage.ENGLISH: "Current location is unavailable.",
        SupportedLanguage.HINDI: "वर्तमान लोकेशन उपलब्ध नहीं है।",
        SupportedLanguage.MARATHI: "सध्याचे स्थान उपलब्ध नाही.",
    },

    # 4. Navigation
    "routes_found": {
        SupportedLanguage.ENGLISH: "Found {count} routes to {destination}.",
        SupportedLanguage.HINDI: "{destination} के लिए {count} रास्ते मिले हैं।",
        SupportedLanguage.MARATHI: "{destination} साठी {count} मार्ग सापडले आहेत.",
    },
    "route_summary": {
        SupportedLanguage.ENGLISH: "Route {route_id} via {summary}: distance {distance}, accessibility score {score} out of 100.",
        SupportedLanguage.HINDI: "रास्ता {route_id} वाया {summary}: दूरी {distance}, सुगमता स्कोर 100 में से {score}।",
        SupportedLanguage.MARATHI: "मार्ग {route_id} मार्गे {summary}: अंतर {distance}, सुलभता गुण 100 पैकी {score}.",
    },
    "route_recommended": {
        SupportedLanguage.ENGLISH: "Route {route_id} via {summary} is recommended as the safest path with an accessibility score of {score} out of 100.",
        SupportedLanguage.HINDI: "रास्ता {route_id} वाया {summary} सबसे सुरक्षित रास्ता चुना गया है, जिसका सुगमता स्कोर 100 में से {score} है।",
        SupportedLanguage.MARATHI: "मार्ग {route_id} मार्गे {summary} हा सर्वात सुरक्षित मार्ग शिफारस केला आहे, ज्याचे सुलभता गुण 100 पैकी {score} आहेत.",
    },
    "navigation_started": {
        SupportedLanguage.ENGLISH: "Starting navigation towards {destination}.",
        SupportedLanguage.HINDI: "{destination} के लिए नेविगेशन शुरू किया जा रहा है।",
        SupportedLanguage.MARATHI: "{destination} साठी नेव्हिगेशन सुरू केले जात आहे.",
    },
    "navigation_approach": {
        SupportedLanguage.ENGLISH: "In {distance} meters, {instruction}.",
        SupportedLanguage.HINDI: "{distance} मीटर में, {instruction}।",
        SupportedLanguage.MARATHI: "{distance} मीटरमध्ये, {instruction}.",
    },
    "navigation_turn_now": {
        SupportedLanguage.ENGLISH: "{instruction}.",
        SupportedLanguage.HINDI: "{instruction}।",
        SupportedLanguage.MARATHI: "{instruction}.",
    },
    "navigation_continue_straight": {
        SupportedLanguage.ENGLISH: "Continue straight for {distance} meters.",
        SupportedLanguage.HINDI: "{distance} मीटर सीधे चलते रहें।",
        SupportedLanguage.MARATHI: "{distance} मीटर सरळ पुढे चालत रहा.",
    },
    "navigation_arrived": {
        SupportedLanguage.ENGLISH: "You have arrived at {destination}.",
        SupportedLanguage.HINDI: "आप {destination} पहुँच गए हैं।",
        SupportedLanguage.MARATHI: "आपण {destination} येथे पोहोचला आहात.",
    },
    "navigation_off_route": {
        SupportedLanguage.ENGLISH: "You appear to be off route. Please return to the suggested path.",
        SupportedLanguage.HINDI: "आप रास्ते से भटक गए हैं। कृपया सुझाए गए रास्ते पर वापस आएं।",
        SupportedLanguage.MARATHI: "आपण मार्गावरून भरकटले आहात. कृपया सुचवलेल्या मार्गावर परत या.",
    },
    "navigation_progress_query": {
        SupportedLanguage.ENGLISH: "Navigating to {destination}. Next: {instruction}. Distance remaining: {distance}.",
        SupportedLanguage.HINDI: "{destination} के लिए नेविगेट कर रहे हैं। अगला: {instruction}। बची हुई दूरी: {distance}।",
        SupportedLanguage.MARATHI: "{destination} कडे नेव्हिगेट करत आहे. पुढील: {instruction}. उर्वरित अंतर: {distance}.",
    },
    "navigation_turn_now_simple": {
        SupportedLanguage.ENGLISH: "Turn {direction} now.",
        SupportedLanguage.HINDI: "अभी {direction} मुड़ें।",
        SupportedLanguage.MARATHI: "आता {direction} वळा.",
    },
    "navigation_distance_to_dest": {
        SupportedLanguage.ENGLISH: "You are {distance} from {destination}.",
        SupportedLanguage.HINDI: "{destination} {distance} दूर है।",
        SupportedLanguage.MARATHI: "{destination} {distance} दूर आहे.",
    },
    "navigation_rerouting": {
        SupportedLanguage.ENGLISH: "Rerouting to {destination}.",
        SupportedLanguage.HINDI: "{destination} के लिए नया रास्ता खोजा जा रहा है।",
        SupportedLanguage.MARATHI: "{destination} साठी नवीन मार्ग शोधत आहे.",
    },
    "navigation_reroute_unavailable": {
        SupportedLanguage.ENGLISH: "Rerouting is currently unavailable. Please return to the suggested path.",
        SupportedLanguage.HINDI: "नया रास्ता उपलब्ध नहीं है। कृपया सुझाए गए रास्ते पर वापस आएं।",
        SupportedLanguage.MARATHI: "नवीन मार्ग उपलब्ध नाही. कृपया सुचवलेल्या मार्गावर परत या.",
    },
    "navigation_gps_lost": {
        SupportedLanguage.ENGLISH: "GPS signal lost. Waiting for location update.",
        SupportedLanguage.HINDI: "जीपीएस सिग्नल चला गया है। लोकेशन अपडेट की प्रतीक्षा है।",
        SupportedLanguage.MARATHI: "जीपीएस सिग्नल गमावला आहे. स्थान अपडेटची वाट पाहत आहे.",
    },
    "navigation_gps_stale": {
        SupportedLanguage.ENGLISH: "GPS signal is weak or stale.",
        SupportedLanguage.HINDI: "जीपीएस सिग्नल कमजोर है।",
        SupportedLanguage.MARATHI: "जीपीएस सिग्नल कमकुवत आहे.",
    },
    "navigation_stopped": {
        SupportedLanguage.ENGLISH: "Navigation stopped.",
        SupportedLanguage.HINDI: "नेविगेशन बंद कर दिया गया है।",
        SupportedLanguage.MARATHI: "नेव्हिगेशन थांबवले आहे.",
    },
    "no_active_navigation": {
        SupportedLanguage.ENGLISH: "No active navigation to stop.",
        SupportedLanguage.HINDI: "रोकने के लिए कोई सक्रिय नेविगेशन नहीं है।",
        SupportedLanguage.MARATHI: "थांबवण्यासाठी कोणतेही सक्रिय नेव्हिगेशन नाही.",
    },
    "navigation_failed": {
        SupportedLanguage.ENGLISH: "Sorry, I could not find a route to that destination.",
        SupportedLanguage.HINDI: "क्षमा करें, उस गंतव्य के लिए कोई रास्ता नहीं मिला।",
        SupportedLanguage.MARATHI: "क्षमस्व, त्या गंतव्यासाठी कोणताही मार्ग सापडला नाही.",
    },

    # 5. Scene & Hazard
    "scene_prompt": {
        SupportedLanguage.ENGLISH: "Camera ready. Surroundings will be analyzed.",
        SupportedLanguage.HINDI: "कैमरा तैयार है। आसपास के दृश्य का विश्लेषण किया जा रहा है।",
        SupportedLanguage.MARATHI: "कॅमेरा तयार आहे. आसपासच्या परिसराचे विश्लेषण केले जात आहे.",
    },
    "hazard_warning": {
        SupportedLanguage.ENGLISH: "Warning! {object} is {distance} on your {direction}.",
        SupportedLanguage.HINDI: "चेतावनी! {direction} {distance} {object} है।",
        SupportedLanguage.MARATHI: "धोका! {direction} {distance} {object} आहे.",
    },
    "scene_hazard_alert": {
        SupportedLanguage.ENGLISH: "Warning! {object} is {distance} {direction}.",
        SupportedLanguage.HINDI: "चेतावनी! {direction} {distance} {object} है।",
        SupportedLanguage.MARATHI: "धोका! {direction} {distance} {object} आहे.",
    },
    "scene_obstacle_alert": {
        SupportedLanguage.ENGLISH: "{object} {distance} {direction}.",
        SupportedLanguage.HINDI: "{direction} {distance} {object} है।",
        SupportedLanguage.MARATHI: "{direction} {distance} {object} आहे.",
    },
    "scene_path_clear": {
        SupportedLanguage.ENGLISH: "Path ahead appears clear.",
        SupportedLanguage.HINDI: "सामने का रास्ता साफ है।",
        SupportedLanguage.MARATHI: "समोरील रस्ता मोकळा आहे.",
    },
    "scene_caption": {
        SupportedLanguage.ENGLISH: "{caption}",
        SupportedLanguage.HINDI: "{caption}",
        SupportedLanguage.MARATHI: "{caption}",
    },

    # 6. Language Switch Confirmation
    "language_switched": {
        SupportedLanguage.ENGLISH: "Language switched to English.",
        SupportedLanguage.HINDI: "भाषा बदलकर हिंदी कर दी गई है।",
        SupportedLanguage.MARATHI: "भाषा बदलून मराठी करण्यात आली आहे.",
    },
}

# Direction Dictionaries
DIRECTIONS = {
    "left": {
        SupportedLanguage.ENGLISH: "on your left",
        SupportedLanguage.HINDI: "बाईं ओर",
        SupportedLanguage.MARATHI: "डावीकडे",
    },
    "right": {
        SupportedLanguage.ENGLISH: "on your right",
        SupportedLanguage.HINDI: "दाहिनी ओर",
        SupportedLanguage.MARATHI: "उजवीकडे",
    },
    "ahead": {
        SupportedLanguage.ENGLISH: "ahead",
        SupportedLanguage.HINDI: "सामने",
        SupportedLanguage.MARATHI: "समोर",
    },
    "center": {
        SupportedLanguage.ENGLISH: "ahead",
        SupportedLanguage.HINDI: "सामने",
        SupportedLanguage.MARATHI: "समोर",
    },
}

# Distance Dictionaries
DISTANCES = {
    "very close": {
        SupportedLanguage.ENGLISH: "very close",
        SupportedLanguage.HINDI: "बहुत पास",
        SupportedLanguage.MARATHI: "खूप जवळ",
    },
    "close": {
        SupportedLanguage.ENGLISH: "close",
        SupportedLanguage.HINDI: "पास",
        SupportedLanguage.MARATHI: "जवळ",
    },
    "medium distance": {
        SupportedLanguage.ENGLISH: "at medium distance",
        SupportedLanguage.HINDI: "मध्यम दूरी पर",
        SupportedLanguage.MARATHI: "मध्यम अंतरावर",
    },
    "medium": {
        SupportedLanguage.ENGLISH: "at medium distance",
        SupportedLanguage.HINDI: "मध्यम दूरी पर",
        SupportedLanguage.MARATHI: "मध्यम अंतरावर",
    },
    "far": {
        SupportedLanguage.ENGLISH: "far",
        SupportedLanguage.HINDI: "दूर",
        SupportedLanguage.MARATHI: "दूर",
    },
    "unknown": {
        SupportedLanguage.ENGLISH: "",
        SupportedLanguage.HINDI: "",
        SupportedLanguage.MARATHI: "",
    }
}

# Complete COCO (80 Classes) & Navigation Objects
OBJECT_NAMES = {
    # People & Transport
    "person": {SupportedLanguage.ENGLISH: "person", SupportedLanguage.HINDI: "व्यक्ति", SupportedLanguage.MARATHI: "व्यक्ती"},
    "bicycle": {SupportedLanguage.ENGLISH: "bicycle", SupportedLanguage.HINDI: "साइकिल", SupportedLanguage.MARATHI: "सायकल"},
    "car": {SupportedLanguage.ENGLISH: "car", SupportedLanguage.HINDI: "कार", SupportedLanguage.MARATHI: "गाडी"},
    "motorcycle": {SupportedLanguage.ENGLISH: "motorcycle", SupportedLanguage.HINDI: "मोटरसाइकिल", SupportedLanguage.MARATHI: "मोटारसायकल"},
    "airplane": {SupportedLanguage.ENGLISH: "airplane", SupportedLanguage.HINDI: "हवाई जहाज़", SupportedLanguage.MARATHI: "विमान"},
    "bus": {SupportedLanguage.ENGLISH: "bus", SupportedLanguage.HINDI: "बस", SupportedLanguage.MARATHI: "बस"},
    "train": {SupportedLanguage.ENGLISH: "train", SupportedLanguage.HINDI: "ट्रेन", SupportedLanguage.MARATHI: "ट्रेन"},
    "truck": {SupportedLanguage.ENGLISH: "truck", SupportedLanguage.HINDI: "ट्रक", SupportedLanguage.MARATHI: "ट्रक"},
    "boat": {SupportedLanguage.ENGLISH: "boat", SupportedLanguage.HINDI: "नाव", SupportedLanguage.MARATHI: "बोट"},

    # Outdoor & Traffic
    "traffic light": {SupportedLanguage.ENGLISH: "traffic light", SupportedLanguage.HINDI: "ट्रैफ़िक लाइट", SupportedLanguage.MARATHI: "ट्रॅफिक लाइट"},
    "fire hydrant": {SupportedLanguage.ENGLISH: "fire hydrant", SupportedLanguage.HINDI: "फायर हाइड्रेंट", SupportedLanguage.MARATHI: "फायर हायड्रंट"},
    "stop sign": {SupportedLanguage.ENGLISH: "stop sign", SupportedLanguage.HINDI: "स्टॉप साइन", SupportedLanguage.MARATHI: "स्टॉप साइन"},
    "parking meter": {SupportedLanguage.ENGLISH: "parking meter", SupportedLanguage.HINDI: "पार्किंग मीटर", SupportedLanguage.MARATHI: "पार्किंग मीटर"},
    "bench": {SupportedLanguage.ENGLISH: "bench", SupportedLanguage.HINDI: "बेंच", SupportedLanguage.MARATHI: "बाक"},
    "stairs": {SupportedLanguage.ENGLISH: "stairs", SupportedLanguage.HINDI: "सीढ़ियाँ", SupportedLanguage.MARATHI: "पायऱ्या"},
    "door": {SupportedLanguage.ENGLISH: "door", SupportedLanguage.HINDI: "दरवाज़ा", SupportedLanguage.MARATHI: "दार"},
    "tree": {SupportedLanguage.ENGLISH: "tree", SupportedLanguage.HINDI: "पेड़", SupportedLanguage.MARATHI: "झाड"},
    "obstacle": {SupportedLanguage.ENGLISH: "obstacle", SupportedLanguage.HINDI: "बाधा", SupportedLanguage.MARATHI: "अडथळा"},

    # Animals
    "bird": {SupportedLanguage.ENGLISH: "bird", SupportedLanguage.HINDI: "पक्षी", SupportedLanguage.MARATHI: "पक्षी"},
    "cat": {SupportedLanguage.ENGLISH: "cat", SupportedLanguage.HINDI: "बिल्ली", SupportedLanguage.MARATHI: "मांजर"},
    "dog": {SupportedLanguage.ENGLISH: "dog", SupportedLanguage.HINDI: "कुत्ता", SupportedLanguage.MARATHI: "कुत्रा"},
    "horse": {SupportedLanguage.ENGLISH: "horse", SupportedLanguage.HINDI: "घोड़ा", SupportedLanguage.MARATHI: "घोडा"},
    "sheep": {SupportedLanguage.ENGLISH: "sheep", SupportedLanguage.HINDI: "भेड़", SupportedLanguage.MARATHI: "मेंढी"},
    "cow": {SupportedLanguage.ENGLISH: "cow", SupportedLanguage.HINDI: "गाय", SupportedLanguage.MARATHI: "गाय"},
    "elephant": {SupportedLanguage.ENGLISH: "elephant", SupportedLanguage.HINDI: "हाथी", SupportedLanguage.MARATHI: "हत्ती"},
    "bear": {SupportedLanguage.ENGLISH: "bear", SupportedLanguage.HINDI: "भालू", SupportedLanguage.MARATHI: "अस्वल"},
    "zebra": {SupportedLanguage.ENGLISH: "zebra", SupportedLanguage.HINDI: "ज़ेबरा", SupportedLanguage.MARATHI: "झेब्रा"},
    "giraffe": {SupportedLanguage.ENGLISH: "giraffe", SupportedLanguage.HINDI: "जिराफ़", SupportedLanguage.MARATHI: "जिराफ"},

    # Personal Accessories
    "backpack": {SupportedLanguage.ENGLISH: "backpack", SupportedLanguage.HINDI: "बैग", SupportedLanguage.MARATHI: "बॅग"},
    "umbrella": {SupportedLanguage.ENGLISH: "umbrella", SupportedLanguage.HINDI: "छाता", SupportedLanguage.MARATHI: "छत्री"},
    "handbag": {SupportedLanguage.ENGLISH: "handbag", SupportedLanguage.HINDI: "हैंडबैग", SupportedLanguage.MARATHI: "हँडबॅग"},
    "tie": {SupportedLanguage.ENGLISH: "tie", SupportedLanguage.HINDI: "टाई", SupportedLanguage.MARATHI: "टाय"},
    "suitcase": {SupportedLanguage.ENGLISH: "suitcase", SupportedLanguage.HINDI: "सूटकेस", SupportedLanguage.MARATHI: "सूटकेस"},

    # Sports
    "frisbee": {SupportedLanguage.ENGLISH: "frisbee", SupportedLanguage.HINDI: "फ़्रिस्बी", SupportedLanguage.MARATHI: "फ्रीस्बी"},
    "skis": {SupportedLanguage.ENGLISH: "skis", SupportedLanguage.HINDI: "स्की", SupportedLanguage.MARATHI: "स्की"},
    "snowboard": {SupportedLanguage.ENGLISH: "snowboard", SupportedLanguage.HINDI: "स्नोबोर्ड", SupportedLanguage.MARATHI: "स्नोबोर्ड"},
    "sports ball": {SupportedLanguage.ENGLISH: "ball", SupportedLanguage.HINDI: "गेंद", SupportedLanguage.MARATHI: "चेंडू"},
    "kite": {SupportedLanguage.ENGLISH: "kite", SupportedLanguage.HINDI: "पतंग", SupportedLanguage.MARATHI: "पतंग"},
    "baseball bat": {SupportedLanguage.ENGLISH: "baseball bat", SupportedLanguage.HINDI: "बल्ला", SupportedLanguage.MARATHI: "बॅट"},
    "baseball glove": {SupportedLanguage.ENGLISH: "glove", SupportedLanguage.HINDI: "दस्ताना", SupportedLanguage.MARATHI: "हातमोजे"},
    "skateboard": {SupportedLanguage.ENGLISH: "skateboard", SupportedLanguage.HINDI: "स्केटबोर्ड", SupportedLanguage.MARATHI: "स्केटबोर्ड"},
    "surfboard": {SupportedLanguage.ENGLISH: "surfboard", SupportedLanguage.HINDI: "सर्फ़बोर्ड", SupportedLanguage.MARATHI: "सर्फबोर्ड"},
    "tennis racket": {SupportedLanguage.ENGLISH: "tennis racket", SupportedLanguage.HINDI: "रैकेट", SupportedLanguage.MARATHI: "रॅकेट"},

    # Kitchen & Dining
    "bottle": {SupportedLanguage.ENGLISH: "bottle", SupportedLanguage.HINDI: "बोतल", SupportedLanguage.MARATHI: "बाटली"},
    "wine glass": {SupportedLanguage.ENGLISH: "glass", SupportedLanguage.HINDI: "गिलास", SupportedLanguage.MARATHI: "ग्लास"},
    "cup": {SupportedLanguage.ENGLISH: "cup", SupportedLanguage.HINDI: "कप", SupportedLanguage.MARATHI: "कप"},
    "fork": {SupportedLanguage.ENGLISH: "fork", SupportedLanguage.HINDI: "कांटा", SupportedLanguage.MARATHI: "काटा"},
    "knife": {SupportedLanguage.ENGLISH: "knife", SupportedLanguage.HINDI: "चाकू", SupportedLanguage.MARATHI: "सुरी"},
    "spoon": {SupportedLanguage.ENGLISH: "spoon", SupportedLanguage.HINDI: "चम्मच", SupportedLanguage.MARATHI: "चमचा"},
    "bowl": {SupportedLanguage.ENGLISH: "bowl", SupportedLanguage.HINDI: "कटोरी", SupportedLanguage.MARATHI: "वाटी"},
    "banana": {SupportedLanguage.ENGLISH: "banana", SupportedLanguage.HINDI: "केला", SupportedLanguage.MARATHI: "केळे"},
    "apple": {SupportedLanguage.ENGLISH: "apple", SupportedLanguage.HINDI: "सेब", SupportedLanguage.MARATHI: "सफरचंद"},
    "sandwich": {SupportedLanguage.ENGLISH: "sandwich", SupportedLanguage.HINDI: "सैंडविच", SupportedLanguage.MARATHI: "सँडविच"},
    "orange": {SupportedLanguage.ENGLISH: "orange", SupportedLanguage.HINDI: "संतरा", SupportedLanguage.MARATHI: "संत्री"},
    "broccoli": {SupportedLanguage.ENGLISH: "broccoli", SupportedLanguage.HINDI: "ब्रोकली", SupportedLanguage.MARATHI: "ब्रोकोली"},
    "carrot": {SupportedLanguage.ENGLISH: "carrot", SupportedLanguage.HINDI: "गाजर", SupportedLanguage.MARATHI: "गाजर"},
    "hot dog": {SupportedLanguage.ENGLISH: "hot dog", SupportedLanguage.HINDI: "हॉट डॉग", SupportedLanguage.MARATHI: "हॉट डॉग"},
    "pizza": {SupportedLanguage.ENGLISH: "pizza", SupportedLanguage.HINDI: "पिज़्ज़ा", SupportedLanguage.MARATHI: "पिझ्झा"},
    "donut": {SupportedLanguage.ENGLISH: "donut", SupportedLanguage.HINDI: "डोनट", SupportedLanguage.MARATHI: "डोनट"},
    "cake": {SupportedLanguage.ENGLISH: "cake", SupportedLanguage.HINDI: "केक", SupportedLanguage.MARATHI: "केक"},

    # Furniture & Indoor
    "chair": {SupportedLanguage.ENGLISH: "chair", SupportedLanguage.HINDI: "कुर्सी", SupportedLanguage.MARATHI: "खुर्ची"},
    "couch": {SupportedLanguage.ENGLISH: "sofa", SupportedLanguage.HINDI: "सोफ़ा", SupportedLanguage.MARATHI: "सोफा"},
    "potted plant": {SupportedLanguage.ENGLISH: "plant", SupportedLanguage.HINDI: "पौधा", SupportedLanguage.MARATHI: "झाड/रोप"},
    "bed": {SupportedLanguage.ENGLISH: "bed", SupportedLanguage.HINDI: "बिस्तर", SupportedLanguage.MARATHI: "बेड"},
    "dining table": {SupportedLanguage.ENGLISH: "table", SupportedLanguage.HINDI: "मेज़", SupportedLanguage.MARATHI: "टेबल"},
    "table": {SupportedLanguage.ENGLISH: "table", SupportedLanguage.HINDI: "मेज़", SupportedLanguage.MARATHI: "टेबल"},
    "toilet": {SupportedLanguage.ENGLISH: "toilet", SupportedLanguage.HINDI: "शौचालय", SupportedLanguage.MARATHI: "शौचालय"},

    # Electronics & Devices
    "tv": {SupportedLanguage.ENGLISH: "TV", SupportedLanguage.HINDI: "टीवी", SupportedLanguage.MARATHI: "टीव्ही"},
    "laptop": {SupportedLanguage.ENGLISH: "laptop", SupportedLanguage.HINDI: "लैपटॉप", SupportedLanguage.MARATHI: "लॅपटॉप"},
    "mouse": {SupportedLanguage.ENGLISH: "mouse", SupportedLanguage.HINDI: "माउस", SupportedLanguage.MARATHI: "माऊस"},
    "remote": {SupportedLanguage.ENGLISH: "remote", SupportedLanguage.HINDI: "रिमोट", SupportedLanguage.MARATHI: "रिमोट"},
    "keyboard": {SupportedLanguage.ENGLISH: "keyboard", SupportedLanguage.HINDI: "कीबोर्ड", SupportedLanguage.MARATHI: "कीबोर्ड"},
    "cell phone": {SupportedLanguage.ENGLISH: "phone", SupportedLanguage.HINDI: "मोबाइल", SupportedLanguage.MARATHI: "मोबाईल"},
    "phone": {SupportedLanguage.ENGLISH: "phone", SupportedLanguage.HINDI: "मोबाइल", SupportedLanguage.MARATHI: "मोबाईल"},
    "microwave": {SupportedLanguage.ENGLISH: "microwave", SupportedLanguage.HINDI: "माइक्रोवेव", SupportedLanguage.MARATHI: "मायक्रोव्हेव्ह"},
    "oven": {SupportedLanguage.ENGLISH: "oven", SupportedLanguage.HINDI: "ओवन", SupportedLanguage.MARATHI: "ओव्हन"},
    "toaster": {SupportedLanguage.ENGLISH: "toaster", SupportedLanguage.HINDI: "टोस्टर", SupportedLanguage.MARATHI: "टोस्टर"},
    "sink": {SupportedLanguage.ENGLISH: "sink", SupportedLanguage.HINDI: "सिंक", SupportedLanguage.MARATHI: "सिंक"},
    "refrigerator": {SupportedLanguage.ENGLISH: "refrigerator", SupportedLanguage.HINDI: "फ्रिज", SupportedLanguage.MARATHI: "फ्रिज"},
    "book": {SupportedLanguage.ENGLISH: "book", SupportedLanguage.HINDI: "किताब", SupportedLanguage.MARATHI: "पुस्तक"},
    "clock": {SupportedLanguage.ENGLISH: "clock", SupportedLanguage.HINDI: "घड़ी", SupportedLanguage.MARATHI: "घड्याळ"},
    "vase": {SupportedLanguage.ENGLISH: "vase", SupportedLanguage.HINDI: "फूलदान", SupportedLanguage.MARATHI: "फुलदाणी"},
    "scissors": {SupportedLanguage.ENGLISH: "scissors", SupportedLanguage.HINDI: "कैंची", SupportedLanguage.MARATHI: "कात्री"},
    "teddy bear": {SupportedLanguage.ENGLISH: "teddy bear", SupportedLanguage.HINDI: "टेडी बेयर", SupportedLanguage.MARATHI: "टेडी बेअर"},
    "hair drier": {SupportedLanguage.ENGLISH: "hair dryer", SupportedLanguage.HINDI: "हेयर ड्रायर", SupportedLanguage.MARATHI: "हेअर ड्रायर"},
    "toothbrush": {SupportedLanguage.ENGLISH: "toothbrush", SupportedLanguage.HINDI: "टूथब्रश", SupportedLanguage.MARATHI: "टूथब्रश"},
}

