package com.safevision.ai.domain.currency

import android.util.Log

class CurrencyTemporalFilter(
    private val windowSize: Int = 5,
    private val historyDurationMs: Long = 2500L,
    private val minObservationsRequired: Int = 2,
    private val minConfidenceThreshold: Float = 0.70f,
    private val speechCooldownMs: Long = 3500L
) {
    companion object {
        private const val TAG_FILTER = "SafeVision_CurrencyFilter"
    }

    private val candidateHistory = mutableListOf<CurrencyResult>()
    private var lastAnnouncedDenomination: CurrencyDenomination = CurrencyDenomination.UNKNOWN
    private var lastAnnouncementTimestamp: Long = 0L

    /**
     * Ingests a new raw recognition frame and computes temporal stability.
     * Returns a Pair: (stabilizedResult, shouldSpeakAnnouncement).
     */
    @Synchronized
    fun processFrame(rawResult: CurrencyResult): Pair<CurrencyResult, Boolean> {
        val now = System.currentTimeMillis()

        // 1. Purge candidates older than historyDurationMs
        candidateHistory.removeAll { (now - it.timestamp) > historyDurationMs }

        // 2. Add new observation
        candidateHistory.add(rawResult)
        if (candidateHistory.size > windowSize) {
            candidateHistory.removeAt(0)
        }

        // 3. If raw candidate is UNKNOWN, return it directly
        if (rawResult.denomination == CurrencyDenomination.UNKNOWN || rawResult.confidence < minConfidenceThreshold) {
            return Pair(rawResult.copy(isStable = false), false)
        }

        // 4. Count occurrences of the dominant denomination in recent window
        val matches = candidateHistory.filter { it.denomination == rawResult.denomination && it.confidence >= minConfidenceThreshold }
        val observationCount = matches.size

        val avgConfidence = if (matches.isNotEmpty()) {
            matches.map { it.confidence }.average().toFloat()
        } else {
            rawResult.confidence
        }

        val isConfirmed = observationCount >= minObservationsRequired && avgConfidence >= minConfidenceThreshold

        val stabilized = rawResult.copy(
            confidence = avgConfidence,
            isStable = isConfirmed
        )

        // 5. Evaluate Text-to-Speech announcement policy
        var shouldSpeak = false
        if (isConfirmed) {
            val denominationChanged = rawResult.denomination != lastAnnouncedDenomination
            val cooldownElapsed = (now - lastAnnouncementTimestamp) >= speechCooldownMs

            if (denominationChanged || cooldownElapsed) {
                shouldSpeak = true
                lastAnnouncedDenomination = rawResult.denomination
                lastAnnouncementTimestamp = now
                Log.d(TAG_FILTER, "TEMPORAL_CONFIRMED: Denomination=${rawResult.denomination.name}, count=$observationCount/$windowSize, avgConf=${(avgConfidence*100).toInt()}%, willSpeak=true")
            }
        }

        return Pair(stabilized, shouldSpeak)
    }

    @Synchronized
    fun reset() {
        candidateHistory.clear()
        lastAnnouncedDenomination = CurrencyDenomination.UNKNOWN
        lastAnnouncementTimestamp = 0L
        Log.d(TAG_FILTER, "TEMPORAL_FILTER_RESET")
    }
}
