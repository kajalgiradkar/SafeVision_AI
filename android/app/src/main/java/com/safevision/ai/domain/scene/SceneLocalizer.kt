package com.safevision.ai.domain.scene

import com.safevision.ai.data.model.AppLanguage
import com.safevision.ai.data.model.DetectedObject
import com.safevision.ai.data.model.SceneAnalysisResponse

object SceneLocalizer {

    private val OBJECT_NAMES_HI = mapOf(
        // People & Vehicles
        "person" to "व्यक्ति",
        "bicycle" to "साइकिल",
        "car" to "कार",
        "motorcycle" to "मोटरसाइकिल",
        "airplane" to "हवाई जहाज़",
        "bus" to "बस",
        "train" to "ट्रेन",
        "truck" to "ट्रक",
        "boat" to "नाव",

        // Outdoor & Obstacles
        "traffic light" to "ट्रैफ़िक लाइट",
        "fire hydrant" to "फायर हाइड्रेंट",
        "stop sign" to "स्टॉप साइन",
        "parking meter" to "पार्किंग मीटर",
        "bench" to "बेंच",
        "stairs" to "सीढ़ियाँ",
        "door" to "दरवाज़ा",
        "tree" to "पेड़",
        "obstacle" to "बाधा",

        // Animals
        "bird" to "पक्षी",
        "cat" to "बिल्ली",
        "dog" to "कुत्ता",
        "horse" to "घोड़ा",
        "sheep" to "भेड़",
        "cow" to "गाय",
        "elephant" to "हाथी",

        // Accessories & Daily Items
        "backpack" to "बैग",
        "umbrella" to "छाता",
        "handbag" to "हैंडबैग",
        "bottle" to "बोतल",
        "wine glass" to "गिलास",
        "cup" to "कप",
        "fork" to "कांटा",
        "knife" to "चाकू",
        "spoon" to "चम्मच",
        "bowl" to "कटोरी",

        // Furniture & Indoors
        "chair" to "कुर्सी",
        "couch" to "सोफ़ा",
        "potted plant" to "पौधा",
        "bed" to "बिस्तर",
        "dining table" to "मेज़",
        "table" to "मेज़",
        "toilet" to "शौचालय",

        // Electronics
        "tv" to "टीवी",
        "laptop" to "लैपटॉप",
        "mouse" to "माउस",
        "remote" to "रिमोट",
        "keyboard" to "कीबोर्ड",
        "cell phone" to "मोबाइल",
        "phone" to "मोबाइल",
        "microwave" to "माइक्रोवेव",
        "refrigerator" to "फ्रिज",
        "book" to "किताब",
        "clock" to "घड़ी",
        "scissors" to "कैंची"
    )

    private val OBJECT_NAMES_MR = mapOf(
        "person" to "व्यक्ती",
        "bicycle" to "सायकल",
        "car" to "गाडी",
        "motorcycle" to "मोटारसायकल",
        "bus" to "बस",
        "train" to "ट्रेन",
        "truck" to "ट्रक",
        "traffic light" to "ट्रॅफिक लाइट",
        "bench" to "बाक",
        "stairs" to "पायऱ्या",
        "door" to "दार",
        "tree" to "झाड",
        "obstacle" to "अडथळा",
        "dog" to "कुत्रा",
        "cat" to "मांजर",
        "cow" to "गाय",
        "backpack" to "बॅग",
        "umbrella" to "छत्री",
        "bottle" to "बाटली",
        "cup" to "कप",
        "chair" to "खुर्ची",
        "couch" to "सोफा",
        "dining table" to "टेबल",
        "table" to "टेबल",
        "tv" to "टीव्ही",
        "laptop" to "लॅपटॉप",
        "cell phone" to "मोबाईल",
        "phone" to "मोबाईल",
        "book" to "पुस्तक"
    )

    fun localizeObjectName(name: String, language: AppLanguage): String {
        val cleanName = name.lowercase().trim()
        return when (language) {
            AppLanguage.HINDI -> OBJECT_NAMES_HI[cleanName] ?: cleanName
            AppLanguage.MARATHI -> OBJECT_NAMES_MR[cleanName] ?: OBJECT_NAMES_HI[cleanName] ?: cleanName
            AppLanguage.ENGLISH -> cleanName
        }
    }

    fun localizeDirection(direction: String, language: AppLanguage): String {
        val dir = direction.lowercase().trim()
        return when (language) {
            AppLanguage.HINDI -> when (dir) {
                "left" -> "बाईं ओर"
                "right" -> "दाहिनी ओर"
                else -> "सामने"
            }
            AppLanguage.MARATHI -> when (dir) {
                "left" -> "डावीकडे"
                "right" -> "उजवीकडे"
                else -> "समोर"
            }
            AppLanguage.ENGLISH -> when (dir) {
                "left" -> "on your left"
                "right" -> "on your right"
                else -> "ahead"
            }
        }
    }

    fun localizeDistance(distance: String, language: AppLanguage): String {
        val dist = distance.lowercase().trim()
        return when (language) {
            AppLanguage.HINDI -> when {
                dist.contains("very close") -> "बहुत पास"
                dist.contains("close") -> "पास"
                dist.contains("medium") -> "मध्यम दूरी पर"
                dist.contains("far") -> "दूर"
                else -> ""
            }
            AppLanguage.MARATHI -> when {
                dist.contains("very close") -> "खूप जवळ"
                dist.contains("close") -> "जवळ"
                dist.contains("medium") -> "मध्यम अंतरावर"
                dist.contains("far") -> "दूर"
                else -> ""
            }
            AppLanguage.ENGLISH -> when {
                dist.contains("very close") -> "very close"
                dist.contains("close") -> "close"
                dist.contains("medium") -> "at medium distance"
                dist.contains("far") -> "far"
                else -> ""
            }
        }
    }

    /**
     * Builds a natural, concise spoken announcement for the scene in the active language.
     */
    fun buildAnnouncement(analysis: SceneAnalysisResponse, language: AppLanguage): String {
        // 1. If backend already returned localized warning in the right language, use it directly
        val serverWarning = analysis.warnings.firstOrNull()?.trim()
        if (!serverWarning.isNullOrBlank()) {
            if (language == AppLanguage.HINDI && containsDevanagari(serverWarning)) {
                return analysis.warnings.joinToString("। ")
            }
            if (language == AppLanguage.MARATHI && containsDevanagari(serverWarning)) {
                return analysis.warnings.joinToString(". ")
            }
            if (language == AppLanguage.ENGLISH && !containsDevanagari(serverWarning)) {
                return analysis.warnings.joinToString(". ")
            }
        }

        // 2. If no objects detected, announce clear path
        if (analysis.objects.isEmpty()) {
            return when (language) {
                AppLanguage.HINDI -> "सामने का रास्ता साफ है।"
                AppLanguage.MARATHI -> "समोरील रस्ता मोकळा आहे."
                AppLanguage.ENGLISH -> "Path ahead appears clear."
            }
        }

        // 3. Construct natural localized sentence from detected objects
        val topObjects = analysis.objects.take(2)
        val sentences = mutableListOf<String>()

        for (obj in topObjects) {
            val locName = localizeObjectName(obj.name, language)
            val locDir = localizeDirection(obj.direction, language)
            val locDist = localizeDistance(obj.distance, language)

            val sentence = when (language) {
                AppLanguage.HINDI -> {
                    val distStr = if (locDist.isNotBlank()) " $locDist" else ""
                    if (obj.hazard) {
                        "चेतावनी! $locDir$distStr $locName है"
                    } else {
                        "$locDir$distStr $locName है"
                    }
                }
                AppLanguage.MARATHI -> {
                    val distStr = if (locDist.isNotBlank()) " $locDist" else ""
                    if (obj.hazard) {
                        "धोका! $locDir$distStr $locName आहे"
                    } else {
                        "$locDir$distStr $locName आहे"
                    }
                }
                AppLanguage.ENGLISH -> {
                    val distStr = if (locDist.isNotBlank()) " $locDist" else ""
                    if (obj.hazard) {
                        "Warning! $locName is$distStr $locDir"
                    } else {
                        "${locName.replaceFirstChar { it.uppercase() }}$distStr $locDir"
                    }
                }
            }
            sentences.add(sentence)
        }

        return when (language) {
            AppLanguage.HINDI -> sentences.joinToString("। ") + "।"
            AppLanguage.MARATHI -> sentences.joinToString(". ") + "."
            AppLanguage.ENGLISH -> sentences.joinToString(". ") + "."
        }
    }

    private fun containsDevanagari(text: String): Boolean {
        return text.any { it.code in 0x0900..0x097F }
    }
}
