package com.safevision.ai.core.network

import kotlin.math.min
import kotlin.math.pow

class RetryPolicy(
    private val maxAttempts: Int = MAX_RETRIES,
    private val initialDelayMs: Long = 2000L,
    private val maxDelayMs: Long = 10000L,
    private val multiplier: Double = 2.0
) {
    companion object {
        const val MAX_RETRIES = 3

        fun calculateDelay(attempt: Int, initialMs: Long = 2000L, maxMs: Long = 10000L): Long {
            val delays = longArrayOf(2000L, 4000L, 8000L)
            return if (attempt < delays.size) delays[attempt] else maxMs
        }
    }

    private var currentAttempt: Int = 0

    fun canRetry(): Boolean = currentAttempt < maxAttempts

    fun getNextDelayMs(): Long {
        if (!canRetry()) return -1L
        val delay = (initialDelayMs * (multiplier.pow(currentAttempt.toDouble()))).toLong()
        currentAttempt++
        return min(delay, maxDelayMs)
    }

    fun getCurrentAttempt(): Int = currentAttempt

    fun getMaxAttempts(): Int = maxAttempts

    fun hasExceededMaxRetries(): Boolean = currentAttempt >= maxAttempts

    fun reset() {
        currentAttempt = 0
    }
}

