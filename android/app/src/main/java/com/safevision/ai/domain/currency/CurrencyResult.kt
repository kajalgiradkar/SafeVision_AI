package com.safevision.ai.domain.currency

import android.graphics.RectF
import com.safevision.ai.data.model.AppLanguage

enum class CurrencyConfidenceTier {
    HIGH,   // >= 0.85
    MEDIUM, // 0.70 - 0.84
    LOW     // < 0.70
}

data class VisualEvidence(
    val dominantHue: Float = 0f,
    val dominantSaturation: Float = 0f,
    val dominantBrightness: Float = 0f,
    val aspectRatio: Float = 1.0f,
    val isCircular: Boolean = false,
    val matchedColorFamily: String? = null,
    val colorMatchScore: Float = 0f,
    val ocrMatchScore: Float = 0f,
    val ocrTokens: List<String> = emptyList(),
    val roiSource: String = "PRIMARY_ROI"
)

data class CurrencyResult(
    val denomination: CurrencyDenomination = CurrencyDenomination.UNKNOWN,
    val currency: String = "INR",
    val type: CurrencyType = CurrencyType.UNKNOWN,
    val confidence: Float = 0.0f,
    val timestamp: Long = System.currentTimeMillis(),
    val ocrText: String? = null,
    val boundingBox: RectF? = null,
    val visualEvidence: VisualEvidence? = null,
    val isStable: Boolean = false,
    val guidanceMessage: String? = null,
    val candidateCount: Int = 1,
    val secondaryCandidates: List<CurrencyResult> = emptyList()
) {
    fun getConfidenceTier(): CurrencyConfidenceTier {
        return when {
            confidence >= 0.85f -> CurrencyConfidenceTier.HIGH
            confidence >= 0.70f -> CurrencyConfidenceTier.MEDIUM
            else -> CurrencyConfidenceTier.LOW
        }
    }

    fun getFormattedConfidence(): String {
        return "${(confidence * 100).toInt()}%"
    }

    fun isHighOrMediumConfidence(): Boolean = confidence >= 0.70f

    fun getSummaryDescription(language: AppLanguage): String {
        if (denomination == CurrencyDenomination.UNKNOWN) {
            return when (language) {
                AppLanguage.ENGLISH -> guidanceMessage ?: "Scanning for Indian currency notes or coins..."
                AppLanguage.HINDI -> guidanceMessage ?: "भारतीय नोटों या सिक्कों के लिए स्कैन किया जा रहा है..."
                AppLanguage.MARATHI -> guidanceMessage ?: "भारतीय नोट किंवा नाणी शोधत आहे..."
            }
        }

        val name = when (language) {
            AppLanguage.ENGLISH -> denomination.displayName
            AppLanguage.HINDI -> denomination.hindiName
            AppLanguage.MARATHI -> denomination.marathiName
        }

        val statusText = if (isStable) "CONFIRMED" else "ANALYZING"
        val extra = if (secondaryCandidates.isNotEmpty()) " (+${secondaryCandidates.size} other)" else ""
        return "$name • $statusText (${getFormattedConfidence()})$extra"
    }
}
