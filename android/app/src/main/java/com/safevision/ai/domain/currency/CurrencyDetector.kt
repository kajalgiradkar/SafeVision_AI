package com.safevision.ai.domain.currency

import android.graphics.Bitmap
import android.graphics.RectF
import android.util.Log
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

object CurrencyDetector {

    private const val TAG_CURRENCY = "SafeVision_Currency"

    private val RBI_KEYWORDS = listOf(
        "RESERVE", "BANK", "INDIA", "BHARATIYA", "RUPEES", "RUPEE",
        "PROMISE", "GOVERNOR", "CENTRAL", "GUARANTEED", "MAHATMA", "GANDHI",
        "भारतीय", "रिजर्व", "बैंक", "रुपये", "रुपया", "भारत", "सत्यमेव", "जयते"
    )

    private val COIN_KEYWORDS = listOf(
        "RUPEES", "RUPEE", "BHARAT", "INDIA", "रुपये", "रुपया", "भारत", "सत्यमेव"
    )

    /**
     * Evaluates all multi-modal signals (OCR, chromatic distribution, candidate ROIs, geometric contours)
     * from the camera bitmap and text blocks to produce a list of recognized currency candidates.
     */
    fun classifyCurrency(
        bitmap: Bitmap,
        rawOcrText: String,
        textBlocks: List<Pair<RectF, String>> = emptyList(),
        boundingBox: RectF? = null
    ): CurrencyResult {
        val quality = CurrencyPreprocessor.assessFrameQuality(bitmap)
        if (!quality.isUsable && rawOcrText.isBlank() && textBlocks.isEmpty()) {
            Log.w(TAG_CURRENCY, "FRAME_QUALITY_UNUSABLE: avgLum=${quality.averageLuminance}, blur=${quality.blurScore}, guidance=${quality.guidance}")
            return CurrencyResult(
                denomination = CurrencyDenomination.UNKNOWN,
                confidence = 0.20f,
                guidanceMessage = quality.guidance,
                ocrText = rawOcrText
            )
        }

        val candidateRegions = CurrencyPreprocessor.generateCandidateRegions(bitmap.width, bitmap.height, textBlocks)
        val recognizedCandidates = mutableListOf<CurrencyResult>()

        for (candidate in candidateRegions) {
            val colorSig = CurrencyPreprocessor.extractDominantHsv(bitmap, candidate.rect)
            val (aspectRatio, isCircular) = CurrencyPreprocessor.estimateGeometry(bitmap.width, bitmap.height, candidate.rect)
            val combinedText = if (candidate.textHint.isNotBlank()) "${candidate.textHint} $rawOcrText" else rawOcrText

            val result = classifySignals(
                colorSig = colorSig,
                rawOcrText = combinedText,
                aspectRatio = aspectRatio,
                isCircular = candidate.isCoinHint || isCircular,
                boundingBox = candidate.rect,
                roiSource = candidate.sourceLabel
            )

            if (result.denomination != CurrencyDenomination.UNKNOWN && result.confidence >= 0.65f) {
                recognizedCandidates.add(result)
            }
        }

        // If no candidate region passed, evaluate full-frame baseline
        if (recognizedCandidates.isEmpty()) {
            val fullColorSig = CurrencyPreprocessor.extractDominantHsv(bitmap, boundingBox)
            val (aspectRatio, isCircular) = CurrencyPreprocessor.estimateGeometry(bitmap.width, bitmap.height, boundingBox)
            val fallbackResult = classifySignals(
                colorSig = fullColorSig,
                rawOcrText = rawOcrText,
                aspectRatio = aspectRatio,
                isCircular = isCircular,
                boundingBox = boundingBox,
                roiSource = "FULL_FRAME_FALLBACK"
            )
            return fallbackResult
        }

        // Sort candidates by confidence descending
        recognizedCandidates.sortByDescending { it.confidence }
        val primary = recognizedCandidates.first()
        val secondary = recognizedCandidates.drop(1).filter { it.denomination != primary.denomination }

        Log.d(TAG_CURRENCY, "CURRENCY_RECOGNIZED: primary=${primary.denomination.displayName} (conf=${primary.getFormattedConfidence()}, roi=${primary.visualEvidence?.roiSource}), secondaries=${secondary.map { it.denomination.shortLabel }}")

        return primary.copy(
            candidateCount = recognizedCandidates.size,
            secondaryCandidates = secondary
        )
    }

    /**
     * Evaluates raw multi-modal signals (chromatic signature, OCR tokens, geometry)
     * and produces a fused recognition candidate.
     */
    fun classifySignals(
        colorSig: ColorSignature,
        rawOcrText: String,
        aspectRatio: Float = 2.1f,
        isCircular: Boolean = false,
        boundingBox: RectF? = null,
        roiSource: String = "PRIMARY_ROI"
    ): CurrencyResult {
        val normalizedText = rawOcrText.uppercase()
        val tokens = extractCandidateTokens(normalizedText)
        val hasRbiKeywords = containsAnyKeyword(normalizedText, RBI_KEYWORDS)
        val hasCoinKeywords = containsAnyKeyword(normalizedText, COIN_KEYWORDS)

        Log.d(TAG_CURRENCY, "SIGNALS_EVAL: tokens=$tokens, rbiKeywords=$hasRbiKeywords, hue=${colorSig.hue.toInt()}°, sat=${(colorSig.saturation * 100).toInt()}%, aspect=$aspectRatio, circular=$isCircular, roi=$roiSource")

        // 1. Evaluate Note Candidates
        val bestNote = evaluateNoteCandidates(tokens, colorSig, hasRbiKeywords, aspectRatio)

        // 2. Evaluate Coin Candidates
        val bestCoin = evaluateCoinCandidates(tokens, colorSig, hasCoinKeywords, isCircular)

        // 3. Fused Decision based on geometry, multi-signal confidence and candidate type
        val chosen = when {
            isCircular && bestCoin.confidence >= 0.70f -> bestCoin
            !isCircular && bestNote.confidence >= 0.70f -> bestNote
            bestCoin.confidence >= 0.85f && bestCoin.confidence > bestNote.confidence -> bestCoin
            bestNote.confidence >= 0.85f && bestNote.confidence > bestCoin.confidence -> bestNote
            isCircular && bestCoin.confidence >= 0.50f -> bestCoin
            !isCircular && bestNote.confidence >= 0.50f -> bestNote
            bestNote.confidence >= 0.50f -> bestNote
            bestCoin.confidence >= 0.50f -> bestCoin
            else -> CurrencyResult(
                denomination = CurrencyDenomination.UNKNOWN,
                type = if (isCircular) CurrencyType.COIN else CurrencyType.NOTE,
                confidence = max(bestNote.confidence, bestCoin.confidence),
                ocrText = rawOcrText,
                guidanceMessage = if (tokens.isEmpty()) "Move the currency closer." else "Hold the note steady."
            )
        }

        val visualEvidence = VisualEvidence(
            dominantHue = colorSig.hue,
            dominantSaturation = colorSig.saturation,
            dominantBrightness = colorSig.brightness,
            aspectRatio = aspectRatio,
            isCircular = isCircular,
            matchedColorFamily = chosen.denomination.colorDescription,
            ocrMatchScore = if (chosen.denomination != CurrencyDenomination.UNKNOWN) 0.88f else 0.10f,
            ocrTokens = tokens,
            roiSource = roiSource
        )

        return chosen.copy(
            timestamp = System.currentTimeMillis(),
            boundingBox = boundingBox,
            visualEvidence = visualEvidence
        )
    }

    private fun evaluateNoteCandidates(
        tokens: List<String>,
        color: ColorSignature,
        hasRbiKeywords: Boolean,
        aspectRatio: Float
    ): CurrencyResult {
        var topDenom = CurrencyDenomination.UNKNOWN
        var maxConfidence = 0.0f

        val noteDenominations = listOf(
            CurrencyDenomination.INR_500_NOTE,
            CurrencyDenomination.INR_200_NOTE,
            CurrencyDenomination.INR_100_NOTE,
            CurrencyDenomination.INR_50_NOTE,
            CurrencyDenomination.INR_20_NOTE,
            CurrencyDenomination.INR_10_NOTE
        )

        val allNoteTokens = listOf("500", "५००", "200", "२००", "100", "१००", "50", "५०", "20", "२०", "10", "१०")
        val detectedExplicitTokens = tokens.filter { token ->
            val clean = token.removePrefix("₹").removePrefix("RS.").removePrefix("RS").removeSuffix("/-")
            clean in allNoteTokens
        }

        for (denom in noteDenominations) {
            val ocrScore = computeNoteOcrScore(denom, tokens)
            val colorScore = computeNoteColorScore(denom, color)

            val hasConflictingToken = detectedExplicitTokens.isNotEmpty() && ocrScore == 0.0f

            var confidence = 0.0f

            if (ocrScore >= 0.80f && colorScore >= 0.50f) {
                // High multi-modal agreement between OCR and RBI palette
                confidence = 0.88f + (colorScore * 0.08f)
                if (hasRbiKeywords) confidence = min(0.98f, confidence + 0.04f)
            } else if (ocrScore >= 0.80f && color.saturation >= 0.50f && colorScore < 0.20f) {
                // Saturated color conflict (e.g. OCR sees 500 but color is Bright Orange which belongs to 200)
                Log.w(TAG_CURRENCY, "CURRENCY_CONFLICT: OCR detected ${denom.name} but saturated color conflicts ($colorScore)")
                confidence = 0.45f
            } else if (ocrScore >= 0.80f) {
                // Denomination numeral detected: NEVER identify by number alone without supporting signals
                confidence = if (hasRbiKeywords && colorScore >= 0.20f) {
                    0.80f
                } else if (hasRbiKeywords) {
                    0.72f
                } else if (colorScore >= 0.35f) {
                    0.70f
                } else {
                    // Raw number alone on arbitrary paper/background
                    0.45f
                }
            } else if (hasConflictingToken) {
                // Conflicting explicit denomination token in frame for another note
                confidence = 0.20f
            } else if (colorScore >= 0.80f && hasRbiKeywords) {
                // Color match with official RBI currency keywords
                confidence = 0.75f
            } else if (colorScore >= 0.80f && denom != CurrencyDenomination.INR_500_NOTE && color.saturation >= 0.30f && detectedExplicitTokens.isEmpty()) {
                // Vibrant visual color match (e.g. Fluorescent Blue ₹50, Lavender ₹100) without conflicting text
                confidence = 0.72f
            } else {
                confidence = (ocrScore * 0.7f + colorScore * 0.3f) * 0.6f
            }

            if (confidence > maxConfidence) {
                maxConfidence = confidence
                topDenom = denom
            }
        }

        return CurrencyResult(
            denomination = topDenom,
            type = CurrencyType.NOTE,
            confidence = maxConfidence
        )
    }

    private fun evaluateCoinCandidates(
        tokens: List<String>,
        color: ColorSignature,
        hasCoinKeywords: Boolean,
        isCircular: Boolean
    ): CurrencyResult {
        var topDenom = CurrencyDenomination.UNKNOWN
        var maxConfidence = 0.0f

        val coinDenominations = listOf(
            CurrencyDenomination.INR_20_COIN,
            CurrencyDenomination.INR_10_COIN,
            CurrencyDenomination.INR_5_COIN,
            CurrencyDenomination.INR_2_COIN,
            CurrencyDenomination.INR_1_COIN
        )

        for (denom in coinDenominations) {
            val ocrScore = computeCoinOcrScore(denom, tokens)
            val colorScore = computeCoinColorScore(denom, color)

            var confidence = 0.0f
            if (ocrScore >= 0.80f && isCircular) {
                confidence = 0.88f + (colorScore * 0.08f)
                if (hasCoinKeywords) confidence = min(0.97f, confidence + 0.03f)
            } else if (ocrScore >= 0.80f) {
                confidence = 0.76f
            } else if (colorScore >= 0.80f && isCircular) {
                confidence = 0.72f
            } else {
                confidence = (ocrScore * 0.6f + colorScore * 0.4f) * (if (isCircular) 0.8f else 0.4f)
            }

            if (confidence > maxConfidence) {
                maxConfidence = confidence
                topDenom = denom
            }
        }

        return CurrencyResult(
            denomination = topDenom,
            type = CurrencyType.COIN,
            confidence = maxConfidence
        )
    }

    /**
     * OCR scoring for banknotes supporting English, Hindi (Devanagari), currency symbols, and text words.
     */
    private fun computeNoteOcrScore(denom: CurrencyDenomination, tokens: List<String>): Float {
        return when (denom) {
            CurrencyDenomination.INR_500_NOTE -> {
                if (hasAnyToken(tokens, listOf("500", "५००", "5OO", "50O", "FIVE HUNDRED", "500/-", "₹500", "RS500", "RS.500", "पाँच सौ", "पाचशे"))) 0.95f
                else if (hasAnyToken(tokens, listOf("500", "५००"))) 0.90f
                else 0.0f
            }
            CurrencyDenomination.INR_200_NOTE -> {
                if (hasAnyToken(tokens, listOf("200", "२००", "2OO", "20O", "TWO HUNDRED", "200/-", "₹200", "RS200", "RS.200", "दो सौ", "दोनशे"))) 0.95f
                else if (hasAnyToken(tokens, listOf("200", "२००"))) 0.90f
                else 0.0f
            }
            CurrencyDenomination.INR_100_NOTE -> {
                if (hasAnyToken(tokens, listOf("100", "१००", "1OO", "10O", "ONE HUNDRED", "100/-", "₹100", "RS100", "RS.100", "एक सौ", "शंभर"))) 0.95f
                else if (hasAnyToken(tokens, listOf("100", "१००", "HUNDRED"))) 0.85f
                else 0.0f
            }
            CurrencyDenomination.INR_50_NOTE -> {
                if (hasAnyToken(tokens, listOf("50", "५०", "5O", "5 0", "FIFTY", "50/-", "₹50", "RS50", "RS.50", "पचास", "पन्नास"))) 0.95f
                else if (hasAnyToken(tokens, listOf("50", "५०", "FIFTY"))) 0.90f
                else 0.0f
            }
            CurrencyDenomination.INR_20_NOTE -> {
                if (hasAnyToken(tokens, listOf("20", "२०", "2O", "2 0", "TWENTY", "20/-", "₹20", "RS20", "RS.20", "बीस", "वीस"))) 0.95f
                else if (hasAnyToken(tokens, listOf("20", "२०", "TWENTY"))) 0.90f
                else 0.0f
            }
            CurrencyDenomination.INR_10_NOTE -> {
                if (hasAnyToken(tokens, listOf("10", "१०", "1O", "1 0", "TEN", "10/-", "₹10", "RS10", "RS.10", "दस", "दहा"))) 0.95f
                else if (hasAnyToken(tokens, listOf("10", "१०", "TEN"))) 0.90f
                else 0.0f
            }
            else -> 0.0f
        }
    }

    /**
     * OCR scoring for coins.
     */
    private fun computeCoinOcrScore(denom: CurrencyDenomination, tokens: List<String>): Float {
        return when (denom) {
            CurrencyDenomination.INR_20_COIN -> if (hasAnyToken(tokens, listOf("20", "२०", "₹20", "TWENTY"))) 0.90f else 0.0f
            CurrencyDenomination.INR_10_COIN -> if (hasAnyToken(tokens, listOf("10", "१०", "₹10", "TEN"))) 0.90f else 0.0f
            CurrencyDenomination.INR_5_COIN -> if (hasAnyToken(tokens, listOf("5", "५", "₹5", "FIVE"))) 0.90f else 0.0f
            CurrencyDenomination.INR_2_COIN -> if (hasAnyToken(tokens, listOf("2", "२", "₹2", "TWO"))) 0.90f else 0.0f
            CurrencyDenomination.INR_1_COIN -> if (hasAnyToken(tokens, listOf("1", "१", "₹1", "ONE"))) 0.90f else 0.0f
            else -> 0.0f
        }
    }

    /**
     * Visual color matching against Reserve Bank of India (RBI) Mahatma Gandhi New Series palette.
     */
    private fun computeNoteColorScore(denom: CurrencyDenomination, color: ColorSignature): Float {
        val h = color.hue
        val s = color.saturation
        val v = color.brightness

        return when (denom) {
            CurrencyDenomination.INR_500_NOTE -> {
                // Stone Grey: Low saturation (<0.38) or greenish-grey hue (80°..190°)
                if (s < 0.32f && v in 0.30f..0.85f) 0.90f
                else if (s < 0.45f && h in 80f..190f) 0.75f
                else 0.15f
            }
            CurrencyDenomination.INR_200_NOTE -> {
                // Bright Orange / Deep Amber: Hue 18°..50°, Saturation >= 0.25
                if (h in 20f..46f && s >= 0.35f) 0.95f
                else if (h in 16f..54f && s >= 0.22f) 0.75f
                else 0.10f
            }
            CurrencyDenomination.INR_100_NOTE -> {
                // Lavender / Violet-Blue: Hue 210°..300°, Saturation >= 0.15
                if (h in 220f..285f && s >= 0.18f) 0.95f
                else if (h in 205f..310f && s >= 0.12f) 0.75f
                else 0.10f
            }
            CurrencyDenomination.INR_50_NOTE -> {
                // Fluorescent Blue / Cyan / Aqua: Hue 155°..235°, Saturation >= 0.15
                if (h in 165f..225f && s >= 0.20f) 0.95f
                else if (h in 148f..242f && s >= 0.12f) 0.80f
                else 0.10f
            }
            CurrencyDenomination.INR_20_NOTE -> {
                // Greenish Yellow / Light Olive: Hue 50°..95°, Saturation >= 0.25
                if (h in 55f..88f && s >= 0.30f) 0.95f
                else if (h in 46f..98f && s >= 0.18f) 0.75f
                else 0.10f
            }
            CurrencyDenomination.INR_10_NOTE -> {
                // Chocolate Brown: Hue 10°..42°, Saturation >= 0.20, Value in 0.20..0.65
                if (h in 12f..36f && s >= 0.25f && v <= 0.65f) 0.95f
                else if (h in 8f..44f && s >= 0.16f) 0.75f
                else 0.10f
            }
            else -> 0.0f
        }
    }

    /**
     * Visual color matching for Indian metallic coins.
     */
    private fun computeCoinColorScore(denom: CurrencyDenomination, color: ColorSignature): Float {
        val h = color.hue
        val s = color.saturation
        val v = color.brightness

        return when (denom) {
            CurrencyDenomination.INR_20_COIN, CurrencyDenomination.INR_10_COIN -> {
                // Bi-metallic: brass/bronze centre with steel ring (warm golden hue ~ 30°..60°, moderate sat)
                if (h in 28f..65f && s in 0.15f..0.65f) 0.85f else 0.40f
            }
            CurrencyDenomination.INR_5_COIN -> {
                // Nickel-Brass (Golden Yellow): Hue ~ 35°..65°, Saturation >= 0.25
                if (h in 32f..62f && s >= 0.25f) 0.90f else 0.35f
            }
            CurrencyDenomination.INR_2_COIN, CurrencyDenomination.INR_1_COIN -> {
                // Ferritic Stainless Steel: Neutral / Grey, low saturation (<0.22), brightness in 0.35..0.90
                if (s < 0.22f && v in 0.35f..0.90f) 0.85f else 0.40f
            }
            else -> 0.0f
        }
    }

    private fun extractCandidateTokens(text: String): List<String> {
        val cleaned = text.replace("[^A-Z0-9/₹\u0900-\u097F\\s.-]".toRegex(), " ")
        val rawTokens = cleaned.split("\\s+".toRegex()).filter { it.isNotBlank() }

        val validTokens = mutableListOf<String>()
        for (token in rawTokens) {
            // Strip leading rupee or Rs
            val normalized = token.removePrefix("₹").removePrefix("RS.").removePrefix("RS")
            // Filter out 4-digit years (e.g. 2024, 2023) and 6+ digit serial numbers
            if (normalized.matches("^20[12][0-9]$".toRegex())) continue
            if (normalized.length >= 6 && normalized.all { it.isDigit() }) continue

            validTokens.add(token)
            if (normalized != token && normalized.isNotBlank()) {
                validTokens.add(normalized)
            }
        }
        return validTokens
    }

    private fun hasAnyToken(tokens: List<String>, targets: List<String>): Boolean {
        for (t in tokens) {
            val cleanT = t.trim().removePrefix("₹").removePrefix("RS.").removePrefix("RS").removeSuffix("/-")
            for (target in targets) {
                val cleanTarget = target.trim().removePrefix("₹").removePrefix("RS.").removePrefix("RS").removeSuffix("/-")
                if (cleanT.equals(cleanTarget, ignoreCase = true) || t.equals(target, ignoreCase = true)) {
                    return true
                }
            }
        }
        return false
    }

    private fun containsAnyKeyword(text: String, keywords: List<String>): Boolean {
        for (kw in keywords) {
            if (text.contains(kw, ignoreCase = true)) return true
        }
        return false
    }
}
