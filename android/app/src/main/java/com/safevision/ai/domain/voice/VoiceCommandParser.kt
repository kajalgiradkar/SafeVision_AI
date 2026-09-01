package com.safevision.ai.domain.voice

enum class VoiceIntentType {
    NAVIGATION,
    LOCATION,
    EMERGENCY,
    CONFIRM,
    CANCEL,
    STOP,
    REPEAT,
    SCENE,
    TEXT_READER,
    CURRENCY,
    UNKNOWN
}

data class ParsedVoiceCommand(
    val intent: VoiceIntentType,
    val destination: String? = null,
    val rawText: String
)

object VoiceCommandParser {

    fun parse(input: String?): ParsedVoiceCommand {
        if (input.isNullOrBlank()) {
            return ParsedVoiceCommand(VoiceIntentType.UNKNOWN, null, "")
        }

        val text = input.trim()
        val lower = text.lowercase()

        // 1. Emergency Commands
        if (lower.matches(Regex(".*\\b(emergency|sos|help|danger|help me)\\b.*", RegexOption.IGNORE_CASE)) ||
            text.contains("मदद") || text.contains("मदत") || text.contains("आपत्कालीन") || text.contains("संकट") ||
            lower.contains("madad") || lower.contains("madat")
        ) {
            return ParsedVoiceCommand(VoiceIntentType.EMERGENCY, null, text)
        }

        // 2. Text Reader Commands ("Read text", "Text reader", "Read numbers", "मजकूर वाचा", "टेक्स्ट पढ़ो")
        if (lower.matches(Regex(".*\\b(read text|read sign|text reader|read document|read numbers|read label|read board|ocr)\\b.*", RegexOption.IGNORE_CASE)) ||
            text.contains("टेक्स्ट पढ़ो") || text.contains("लिखा हुआ पढ़ो") || text.contains("बोर्ड पढ़ो") || text.contains("टेक्स्ट रीडर") || text.contains("नंबर पढ़ो") ||
            text.contains("मजकूर वाचा") || text.contains("पाटी वाचा") || text.contains("टेक्स्ट वाचा") || text.contains("नंबर वाचा")
        ) {
            return ParsedVoiceCommand(VoiceIntentType.TEXT_READER, null, text)
        }

        // 3. Currency Commands ("Count money", "Currency", "Check note", "नोट पहचानो", "पैसे ओळखा")
        if (lower.matches(Regex(".*\\b(currency|recognize currency|count money|cash reader|check note|read note|money)\\b.*", RegexOption.IGNORE_CASE)) ||
            text.contains("पैसे पहचानो") || text.contains("नोट पहचानो") || text.contains("करेंसी") || text.contains("पैसे गिनो") ||
            text.contains("पैसे ओळखा") || text.contains("नोट ओळखा") || text.contains("करन्सी")
        ) {
            return ParsedVoiceCommand(VoiceIntentType.CURRENCY, null, text)
        }

        // 4. Stop Navigation Commands
        if (lower.matches(Regex(".*\\b(stop|halt|end|quit|exit navigation|stop navigation|pause navigation)\\b.*", RegexOption.IGNORE_CASE)) ||
            text.contains("थांबा") || text.contains("बंद करा") || text.contains("बंद करो") || text.contains("रोको") || text.contains("रुक जाओ") ||
            lower.contains("thamba") || lower.contains("band karo") || lower.contains("ruk jao")
        ) {
            return ParsedVoiceCommand(VoiceIntentType.STOP, null, text)
        }

        // 5. Repeat Commands
        if (lower.matches(Regex(".*\\b(repeat|say again|what did you say|repeat instruction)\\b.*", RegexOption.IGNORE_CASE)) ||
            text.contains("दोहराओ") || text.contains("पुन्हा सांगा") || text.contains("पुन्हा बोला") ||
            text.contains("फिर से बोलो") || lower.contains("dohrao") || lower.contains("punha sanga")
        ) {
            return ParsedVoiceCommand(VoiceIntentType.REPEAT, null, text)
        }

        // 6. Location Query Commands ("Where am I?", "मैं कहाँ हूँ?", "मी कुठे आहे?")
        if (lower.matches(Regex(".*\\b(where am i|my location|current location|where are we|where am i right now|what is my location)\\b.*", RegexOption.IGNORE_CASE)) ||
            text.contains("कहाँ हूँ") || text.contains("कहाँ हु") || text.contains("कहा हूँ") || text.contains("कहा हु") ||
            text.contains("कुठे आहे") || text.contains("माझे स्थान") || text.contains("मेरा स्थान") || text.contains("माझं स्थान") ||
            lower.contains("kahan hun") || lower.contains("kahan hu") || lower.contains("kuthe aahe")
        ) {
            return ParsedVoiceCommand(VoiceIntentType.LOCATION, null, text)
        }

        // 7. Confirmation Commands (Emergency 2-Stage Confirmation)
        val confirmWords = setOf("confirm", "yes", "proceed", "accept", "ok", "okay", "पुष्टि", "पुष्टि करो", "हाँ", "हा", "हो", "नक्की", "pushti", "haan", "ho")
        val words = text.split(Regex("\\s+")).map { it.lowercase() }
        if (words.any { confirmWords.contains(it) } || text.contains("पुष्टि") || text.contains("नक्की")) {
            return ParsedVoiceCommand(VoiceIntentType.CONFIRM, null, text)
        }

        // 8. Cancellation Commands
        val cancelWords = setOf("cancel", "abort", "no", "stop it", "reject", "रद्द", "रद्द करो", "रद्द करा", "नाही", "नको", "मत करो", "radd", "nahi", "nako")
        if (words.any { cancelWords.contains(it) } || text.contains("रद्द")) {
            return ParsedVoiceCommand(VoiceIntentType.CANCEL, null, text)
        }

        // 9. Scene Understanding Commands ("What is in front?", "Describe scene", "कॅमेरा", "सामने क्या है")
        if (lower.matches(Regex(".*\\b(what is in front|describe scene|camera|what do you see|describe|scan scene|look ahead)\\b.*", RegexOption.IGNORE_CASE)) ||
            text.contains("सामने क्या है") || text.contains("पुढ्यात काय आहे") || text.contains("कॅमेरा") || text.contains("कॅमेरा सुरू करा") || text.contains("दृश्य सांगा")
        ) {
            return ParsedVoiceCommand(VoiceIntentType.SCENE, null, text)
        }


        // 8. Navigation Commands
        // English: "Navigate to <destination>", "Take me to <destination>", "Directions to <destination>", "Find route to <destination>"
        val enNavRegex = Regex("^(?:navigate to|take me to|directions to|route to|go to|find route to|how to get to|show route to)\\s+(.+)$", RegexOption.IGNORE_CASE)
        val enMatch = enNavRegex.find(text)
        if (enMatch != null) {
            val dest = enMatch.groupValues[1].trim()
            if (dest.isNotBlank()) return ParsedVoiceCommand(VoiceIntentType.NAVIGATION, dest, text)
        }

        // Hindi: "मुझे <destination> लेकर चलो / ले कर चलो / ले चलो / पहुँचाओ / लेकर चलिए"
        val hiNavRegex1 = Regex("^(?:मुझे|हमे)\\s+(.+?)\\s+(?:लेकर चलो|ले\\s+कर\\s+चलो|ले चलो|लेकर चलिए|पहुँचाओ|पहुँचा दो|ले जा)$", RegexOption.IGNORE_CASE)
        val hiMatch1 = hiNavRegex1.find(text)
        if (hiMatch1 != null) {
            val dest = hiMatch1.groupValues[1].trim()
            if (dest.isNotBlank()) return ParsedVoiceCommand(VoiceIntentType.NAVIGATION, dest, text)
        }

        // Hindi: "<destination> का रास्ता बताओ / का मार्ग दिखाओ / के लिए नेविगेट करो / चलो"
        val hiNavRegex2 = Regex("^(?:मुझे\\s+)?(.+?)\\s+(?:का रास्ता बताओ|का मार्ग दिखाओ|के लिए नेविगेट करो|का रास्ता|चलो)$", RegexOption.IGNORE_CASE)
        val hiMatch2 = hiNavRegex2.find(text)
        if (hiMatch2 != null) {
            val dest = hiMatch2.groupValues[1].trim()
            if (dest.isNotBlank()) return ParsedVoiceCommand(VoiceIntentType.NAVIGATION, dest, text)
        }

        // Marathi: "मला <destination> कडे घेऊन चला / चा मार्ग दाखवा / कडे नेऊन चला"
        val mrNavRegex = Regex("^(?:मला)\\s+(.+?)\\s+(?:कडे घेऊन चला|घेऊन चला|चा मार्ग दाखवा|कडे चला|कडे नेऊन चला|ला घेऊन चला)$", RegexOption.IGNORE_CASE)
        val mrMatch = mrNavRegex.find(text)
        if (mrMatch != null) {
            val dest = mrMatch.groupValues[1].trim()
            if (dest.isNotBlank()) return ParsedVoiceCommand(VoiceIntentType.NAVIGATION, dest, text)
        }

        // Fallback: If input starts with or contains "navigate", "station", "hospital", "bus stand", etc.
        if (lower.contains("navigate") || lower.contains("station") || lower.contains("hospital") || lower.contains("stand")) {
            val fallbackDest = text.replace(Regex("(?i)^(navigate to|take me to|go to|directions to)\\s*"), "").trim()
            if (fallbackDest.isNotBlank()) {
                return ParsedVoiceCommand(VoiceIntentType.NAVIGATION, fallbackDest, text)
            }
        }

        return ParsedVoiceCommand(VoiceIntentType.UNKNOWN, null, text)
    }
}
