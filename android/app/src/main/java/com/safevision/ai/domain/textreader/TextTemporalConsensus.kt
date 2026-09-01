package com.safevision.ai.domain.textreader

import java.util.ArrayDeque
import java.util.Locale

data class TextObservation(
    val fullText: String,
    val numbers: List<ExtractedNumberItem>,
    val qualityScore: Float,
    val timestamp: Long = System.currentTimeMillis()
)

data class ProgressiveReadingResult(
    val readingResult: TextReadingResult,
    val speechDelta: String?,
    val shouldSpeak: Boolean
)

/**
 * TextTemporalConsensus
 *
 * Fast, progressive reading and semantic deduplication engine.
 * Eliminates artificial multi-frame waiting delays and speaks new text
 * as soon as it is detected without repeating already-spoken content.
 */
class TextTemporalConsensus(
    private val windowSize: Int = 3,
    private val duplicateTokenWindow: Int = 60 // Keep history of recent spoken tokens
) {

    private val observations = ArrayDeque<TextObservation>()
    private val spokenTokensHistory = mutableListOf<String>()
    private val spokenNumbersHistory = mutableSetOf<String>()
    private var lastSpokenTimestamp: Long = 0L
    private var lastSpokenFullText: String = ""

    /**
     * Scores the quality of raw OCR text ($0.0 \dots 1.0$).
     * Filters out non-words and repetitive symbol noise while preserving valid short words and numbers.
     */
    fun scoreTextQuality(text: String): Float {
        val clean = text.trim()
        if (clean.isBlank()) return 0.0f

        // Check for obvious garbage patterns like "|||||", ".....", "-----"
        val nonSymbolChars = clean.count { it.isLetterOrDigit() || it == '₹' }
        val totalChars = clean.length
        if (totalChars > 0 && (nonSymbolChars.toFloat() / totalChars) < 0.40f) {
            return 0.10f
        }

        // Check for repetitive identical characters like "lllllll" or "1111111"
        if (clean.length >= 4 && clean.toSet().size <= 2) {
            return 0.15f
        }

        // Legitimate short valid tokens (signs, numbers, room numbers, buttons)
        val validShortTokens = setOf(
            "STOP", "EXIT", "YES", "NO", "IN", "OUT", "GO", "BUS", "GATE", "ROOM", "OPEN", "CLOSE",
            "₹10", "₹20", "₹50", "₹100", "₹200", "₹500", "10", "20", "50", "100", "200", "500", "204",
            "500 RUPEES", "ROOM 204"
        )
        if (clean.uppercase(Locale.US) in validShortTokens) {
            return 0.95f
        }

        // Standard scoring based on character count and word density
        val wordCount = clean.split("\\s+".toRegex()).count { it.isNotBlank() }
        val score = when {
            wordCount >= 4 -> 0.90f
            wordCount in 2..3 -> 0.85f
            clean.any { it.isDigit() } -> 0.88f
            clean.length >= 3 -> 0.78f
            else -> 0.45f
        }
        return score
    }

    /**
     * Evaluates an incoming OCR frame and computes progressive speech delta.
     * Speaks immediately on the first valid observation and deduplicates subsequent frames.
     */
    @Synchronized
    fun addFrameObservation(
        rawText: String,
        numbers: List<ExtractedNumberItem>,
        mode: ReadingMode,
        now: Long = System.currentTimeMillis()
    ): ProgressiveReadingResult {
        val quality = scoreTextQuality(rawText)
        val cleanText = if (quality >= 0.35f) rawText.trim() else ""
        val validNumbers = if (quality >= 0.35f) numbers else emptyList()

        if (cleanText.isBlank() && validNumbers.isEmpty()) {
            val emptyResult = TextReadingResult(readingMode = mode, timestamp = now)
            return ProgressiveReadingResult(emptyResult, speechDelta = null, shouldSpeak = false)
        }

        observations.addLast(TextObservation(cleanText, validNumbers, quality, now))
        while (observations.size > windowSize) {
            observations.removeFirst()
        }

        val result = TextReadingResult(
            fullText = cleanText,
            numbers = validNumbers,
            readingMode = mode,
            formattedSpeech = if (mode == ReadingMode.FULL_TEXT) cleanText else validNumbers.joinToString(". ") { it.spokenText },
            timestamp = now
        )

        var speechDelta: String? = null
        var shouldSpeak = false

        when (mode) {
            ReadingMode.FULL_TEXT -> {
                val delta = computeProgressiveTextDelta(cleanText)
                if (delta.isNotBlank()) {
                    speechDelta = delta
                    shouldSpeak = true
                    lastSpokenTimestamp = now
                    lastSpokenFullText = cleanText
                }
            }
            ReadingMode.NUMBERS_ONLY -> {
                val deltaNumbers = mutableListOf<ExtractedNumberItem>()
                for (num in validNumbers) {
                    val key = "${num.category}_${num.normalized}"
                    if (!spokenNumbersHistory.contains(key)) {
                        spokenNumbersHistory.add(key)
                        deltaNumbers.add(num)
                    }
                }

                if (deltaNumbers.isNotEmpty()) {
                    speechDelta = deltaNumbers.joinToString(". ") { it.spokenText }
                    shouldSpeak = true
                    lastSpokenTimestamp = now
                }
            }
        }

        return ProgressiveReadingResult(result, speechDelta, shouldSpeak)
    }

    /**
     * Extracts newly discovered tokens/phrases that have not been recently spoken.
     */
    private fun computeProgressiveTextDelta(text: String): String {
        val tokens = text.split("\\s+".toRegex()).filter { it.isNotBlank() }
        if (tokens.isEmpty()) return ""

        val normalizedTokens = tokens.map { it.lowercase(Locale.US).trim('.', ',', ':', ';', '!', '?') }

        // If history is empty, speak everything and record tokens
        if (spokenTokensHistory.isEmpty()) {
            spokenTokensHistory.addAll(normalizedTokens)
            return text
        }

        // If current text is identical to last spoken full text, remain silent
        if (text.equals(lastSpokenFullText, ignoreCase = true)) {
            return ""
        }

        // Find consecutive new tokens at the end (e.g. "RESERVE BANK" -> "RESERVE BANK OF INDIA" -> delta: "OF INDIA")
        var matchCount = 0
        while (matchCount < tokens.size && matchCount < spokenTokensHistory.size) {
            val historyIdx = spokenTokensHistory.size - matchCount - 1
            val currentIdx = tokens.size - matchCount - 1
            if (spokenTokensHistory[historyIdx] == normalizedTokens[currentIdx]) {
                matchCount++
            } else {
                break
            }
        }

        // If the end matches, check if new tokens exist after prefix
        val newTokens = mutableListOf<String>()
        val newNormalized = mutableListOf<String>()

        for (i in tokens.indices) {
            val norm = normalizedTokens[i]
            if (!spokenTokensHistory.contains(norm)) {
                newTokens.add(tokens[i])
                newNormalized.add(norm)
            }
        }

        if (newTokens.isNotEmpty()) {
            spokenTokensHistory.addAll(newNormalized)
            while (spokenTokensHistory.size > duplicateTokenWindow) {
                spokenTokensHistory.removeAt(0)
            }
            return newTokens.joinToString(" ")
        }

        // Check if full phrase is a new disjoint phrase
        val isEntirelyNew = normalizedTokens.any { !spokenTokensHistory.contains(it) }
        if (isEntirelyNew) {
            spokenTokensHistory.addAll(normalizedTokens)
            while (spokenTokensHistory.size > duplicateTokenWindow) {
                spokenTokensHistory.removeAt(0)
            }
            return text
        }

        return ""
    }

    /**
     * Returns true if text or numbers were successfully spoken recently within windowMs.
     */
    fun hasRecentlyReadText(now: Long = System.currentTimeMillis(), windowMs: Long = 3000L): Boolean {
        return (now - lastSpokenTimestamp) < windowMs && lastSpokenTimestamp > 0L
    }

    @Synchronized
    fun reset() {
        observations.clear()
        spokenTokensHistory.clear()
        spokenNumbersHistory.clear()
        lastSpokenTimestamp = 0L
        lastSpokenFullText = ""
    }
}
