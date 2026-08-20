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
        SupportedLanguage.HINDI: "चेतावनी! {object} आपकी {direction} {distance} है।",
        SupportedLanguage.MARATHI: "धोका! {object} आपल्या {direction} {distance} आहे.",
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
        SupportedLanguage.ENGLISH: "left",
        SupportedLanguage.HINDI: "बाईं ओर",
        SupportedLanguage.MARATHI: "डावीकडे",
    },
    "right": {
        SupportedLanguage.ENGLISH: "right",
        SupportedLanguage.HINDI: "दाहिनी ओर",
        SupportedLanguage.MARATHI: "उजवीकडे",
    },
    "ahead": {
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
    "far": {
        SupportedLanguage.ENGLISH: "far",
        SupportedLanguage.HINDI: "दूर",
        SupportedLanguage.MARATHI: "दूर",
    },
    "unknown": {
        SupportedLanguage.ENGLISH: "nearby",
        SupportedLanguage.HINDI: "आसपास",
        SupportedLanguage.MARATHI: "जवळपास",
    }
}

# Common Object Dictionaries
OBJECT_NAMES = {
    "car": {SupportedLanguage.ENGLISH: "car", SupportedLanguage.HINDI: "कार", SupportedLanguage.MARATHI: "गाडी"},
    "truck": {SupportedLanguage.ENGLISH: "truck", SupportedLanguage.HINDI: "ट्रक", SupportedLanguage.MARATHI: "ट्रक"},
    "bus": {SupportedLanguage.ENGLISH: "bus", SupportedLanguage.HINDI: "बस", SupportedLanguage.MARATHI: "बस"},
    "motorcycle": {SupportedLanguage.ENGLISH: "motorcycle", SupportedLanguage.HINDI: "मोटरसाइकिल", SupportedLanguage.MARATHI: "मोटारसायकल"},
    "bicycle": {SupportedLanguage.ENGLISH: "bicycle", SupportedLanguage.HINDI: "साइकिल", SupportedLanguage.MARATHI: "सायकल"},
    "person": {SupportedLanguage.ENGLISH: "person", SupportedLanguage.HINDI: "व्यक्ति", SupportedLanguage.MARATHI: "व्यक्ती"},
    "dog": {SupportedLanguage.ENGLISH: "dog", SupportedLanguage.HINDI: "कुत्ता", SupportedLanguage.MARATHI: "कुत्रा"},
    "chair": {SupportedLanguage.ENGLISH: "chair", SupportedLanguage.HINDI: "कुर्सी", SupportedLanguage.MARATHI: "खुर्ची"},
    "stairs": {SupportedLanguage.ENGLISH: "stairs", SupportedLanguage.HINDI: "सीढ़ियाँ", SupportedLanguage.MARATHI: "पायऱ्या"},
    "obstacle": {SupportedLanguage.ENGLISH: "obstacle", SupportedLanguage.HINDI: "बाधा", SupportedLanguage.MARATHI: "अडथळा"},
}
