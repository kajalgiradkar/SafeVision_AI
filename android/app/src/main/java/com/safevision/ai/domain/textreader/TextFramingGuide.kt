package com.safevision.ai.domain.textreader

import android.util.Log
import kotlin.math.max
import kotlin.math.min

/**
 * High-level instruction states for rare, calm camera guidance.
 */
enum class TextFramingState {
    SEARCHING,        // P0: Empty scene -> "Point your camera at text." on entry
    NEEDS_LEFT,       // P1: Text cut off on LEFT edge -> "Move left." (only after stall)
    NEEDS_RIGHT,      // P1: Text cut off on RIGHT edge -> "Move right." (only after stall)
    NEEDS_UP,         // P1: Text cut off on TOP edge -> "Move up." (only after stall)
    NEEDS_DOWN,       // P1: Text cut off on BOTTOM edge -> "Move down." (only after stall)
    NEEDS_CLOSER,     // P2: Text is too small -> "Move closer."
    NEEDS_BACK,       // P3: Text spans opposing edges -> "Move back."
    NEEDS_STEADY,     // P4: Motion blur -> "Hold steady."
    NEEDS_LIGHT,      // P5: Low lighting -> "More light needed."
    NEEDS_GLARE,      // P6: Glare -> "Reduce glare."
    READY,            // P7: Text framed -> Silent (no announcement, OCR reads directly)
    READING           // P8: Actively speaking OCR -> Guidance is 100% silent
}

/**
 * Normalized margin distances from text bounding box to the frame borders [0.0 .. 1.0].
 */
data class EdgeMargins(
    val left: Float = 0f,
    val right: Float = 0f,
    val top: Float = 0f,
    val bottom: Float = 0f
)

/**
 * Structured evaluation result returned by TextFramingGuide for each evaluated frame.
 */
data class FramingEvaluation(
    val state: TextFramingState = TextFramingState.SEARCHING,
    val spokenGuidance: String? = null,
    val confidence: Float = 0f,
    val isFramingStable: Boolean = true,
    val edgeMargins: EdgeMargins = EdgeMargins(),
    val aggregateBoundingBox: TextBoundingBox? = null,
    val reason: String = "",
    val timestamp: Long = System.currentTimeMillis()
)

/**
 * TextFramingGuide
 *
 * Fast, calm, blind-first camera framing guide.
 * Designed to speak RARELY and stay silent while OCR is actively reading.
 */
class TextFramingGuide(
    val horizontalMarginThreshold: Float = 0.08f,
    val horizontalMarginExitThreshold: Float = 0.12f,
    val verticalMarginThreshold: Float = 0.08f,
    val verticalMarginExitThreshold: Float = 0.12f,
    val minTextAreaRatio: Float = 0.020f,
    val maxTextAreaRatio: Float = 0.90f,
    val minGuidanceCooldownMs: Long = 4500L,       // Minimum 4.5s cooldown between guidance cues
    val stallBeforeGuidanceMs: Long = 3000L        // Wait 3s before suggesting camera movement
) {

    companion object {
        private const val TAG = "SafeVision_Framing"
    }

    private var currentState: TextFramingState = TextFramingState.SEARCHING
    private var lastSpokenState: TextFramingState? = null
    private var lastSpokenTimeMs: Long = 0L
    private var hasSpokenInitialPrompt: Boolean = false
    private var lastEmptySceneTimeMs: Long = 0L
    private var totalGuidanceSpokenCount: Int = 0

    // Stalled clipping tracking
    private var firstClippedTimeMs: Long = 0L
    private var baselineMargin: Float = 0f
    private var lockedDirection: TextFramingState? = null

    @Synchronized
    fun reset() {
        currentState = TextFramingState.SEARCHING
        lastSpokenState = null
        lastSpokenTimeMs = 0L
        hasSpokenInitialPrompt = false
        lastEmptySceneTimeMs = 0L
        totalGuidanceSpokenCount = 0
        firstClippedTimeMs = 0L
        baselineMargin = 0f
        lockedDirection = null
    }

    /**
     * Evaluates camera framing geometry and issues rare, calm guidance only when necessary.
     *
     * @param blocks Detected ML Kit OCR text blocks
     * @param sharpness Frame sharpness score
     * @param averageLuminance Frame brightness (0..255)
     * @param isActivelyReading True if TTS is currently speaking OCR text
     * @param hasRecentlyReadText True if OCR text was spoken in the last 3 seconds
     * @param now Current timestamp in ms
     */
    @Synchronized
    fun evaluateFrame(
        blocks: List<TextBlockItem>,
        sharpness: Float = 10.0f,
        averageLuminance: Float = 128.0f,
        isActivelyReading: Boolean = false,
        hasRecentlyReadText: Boolean = false,
        now: Long = System.currentTimeMillis()
    ): FramingEvaluation {
        // 1. If actively reading OCR or text was read recently, STAY COMPLETELY SILENT
        if (isActivelyReading || hasRecentlyReadText) {
            firstClippedTimeMs = 0L
            currentState = TextFramingState.READING
            return FramingEvaluation(
                state = TextFramingState.READING,
                spokenGuidance = null,
                confidence = 1.0f,
                isFramingStable = true,
                reason = "Active reading in progress. Guidance is silent."
            )
        }

        // Filter valid blocks
        val validBlocks = blocks.filter { block ->
            val clean = block.text.trim()
            clean.isNotBlank() && (clean.length >= 2 || clean.all { it.isLetterOrDigit() || it == '₹' })
        }

        // ═════════════════════════════════════════════════════════════════════════
        // Case 0: Empty Scene (No Text Detected)
        // ═════════════════════════════════════════════════════════════════════════
        if (validBlocks.isEmpty()) {
            firstClippedTimeMs = 0L
            lockedDirection = null
            currentState = TextFramingState.SEARCHING

            var spoken: String? = null
            if (!hasSpokenInitialPrompt) {
                hasSpokenInitialPrompt = true
                spoken = "Point your camera at the text."
                lastSpokenState = TextFramingState.SEARCHING
                lastSpokenTimeMs = now
                lastEmptySceneTimeMs = now
                totalGuidanceSpokenCount++
                Log.d(TAG, "TEXT_FRAME_TTS: \"$spoken\" (#$totalGuidanceSpokenCount)")
            }

            return FramingEvaluation(
                state = TextFramingState.SEARCHING,
                spokenGuidance = spoken,
                confidence = 0.0f,
                isFramingStable = false,
                reason = "No text detected."
            )
        }


        if (!hasSpokenInitialPrompt) {
            hasSpokenInitialPrompt = true
        }

        // Calculate aggregate bounding box
        val aggregateBox = computeAggregateBoundingBox(validBlocks)
        val textWidth = aggregateBox.right - aggregateBox.left
        val textHeight = aggregateBox.bottom - aggregateBox.top
        val textAreaRatio = (textWidth * textHeight).coerceIn(0f, 1f)

        val marginL = aggregateBox.left
        val marginR = 1.0f - aggregateBox.right
        val marginT = aggregateBox.top
        val marginB = 1.0f - aggregateBox.bottom
        val edgeMargins = EdgeMargins(left = marginL, right = marginR, top = marginT, bottom = marginB)

        val isClippedL = marginL < horizontalMarginThreshold
        val isClippedR = marginR < horizontalMarginThreshold
        val isClippedT = marginT < verticalMarginThreshold
        val isClippedB = marginB < verticalMarginThreshold

        // ═════════════════════════════════════════════════════════════════════════
        // Case 1: Spanning Opposing Borders / Oversized Text
        // ═════════════════════════════════════════════════════════════════════════
        val isSpanningOpposing = (isClippedL && isClippedR) || (isClippedT && isClippedB) || textAreaRatio > maxTextAreaRatio
        if (isSpanningOpposing) {
            currentState = TextFramingState.NEEDS_BACK
            val spoken = arbitrateGuidance(TextFramingState.NEEDS_BACK, textAreaRatio, isDirectional = false, now = now)
            return FramingEvaluation(
                state = TextFramingState.NEEDS_BACK,
                spokenGuidance = spoken,
                confidence = 0.60f,
                edgeMargins = edgeMargins,
                aggregateBoundingBox = aggregateBox,
                reason = "Text spans opposing borders. Move back."
            )
        }

        // ═════════════════════════════════════════════════════════════════════════
        // Case 2: Directional Clipping (Requires stallBeforeGuidanceMs)
        // ═════════════════════════════════════════════════════════════════════════
        val directionalState = resolveDirectionWithHysteresis(
            marginL, marginR, marginT, marginB,
            isClippedL, isClippedR, isClippedT, isClippedB
        )

        if (directionalState != null) {
            currentState = directionalState

            if (firstClippedTimeMs == 0L) {
                firstClippedTimeMs = now
            }

            // Only speak directional prompt if reading is stalled for >= stallBeforeGuidanceMs
            val isStalled = (now - firstClippedTimeMs) >= stallBeforeGuidanceMs
            val currentMargin = when (directionalState) {
                TextFramingState.NEEDS_RIGHT -> marginR
                TextFramingState.NEEDS_LEFT -> marginL
                TextFramingState.NEEDS_DOWN -> marginB
                TextFramingState.NEEDS_UP -> marginT
                else -> 0f
            }

            val spoken = if (isStalled) {
                arbitrateGuidance(directionalState, currentMargin, isDirectional = true, now = now)
            } else {
                null
            }

            return FramingEvaluation(
                state = directionalState,
                spokenGuidance = spoken,
                confidence = 0.65f,
                edgeMargins = edgeMargins,
                aggregateBoundingBox = aggregateBox,
                reason = "Text clipped: $directionalState (stalled=$isStalled)"
            )
        }

        firstClippedTimeMs = 0L
        lockedDirection = null

        // ═════════════════════════════════════════════════════════════════════════
        // Case 3: Too Small
        // ═════════════════════════════════════════════════════════════════════════
        if (textAreaRatio < minTextAreaRatio && textHeight < 0.05f && validBlocks.size <= 2) {
            currentState = TextFramingState.NEEDS_CLOSER
            val spoken = arbitrateGuidance(TextFramingState.NEEDS_CLOSER, textAreaRatio, isDirectional = false, now = now)
            return FramingEvaluation(
                state = TextFramingState.NEEDS_CLOSER,
                spokenGuidance = spoken,
                confidence = 0.60f,
                edgeMargins = edgeMargins,
                aggregateBoundingBox = aggregateBox,
                reason = "Text too small. Move closer."
            )
        }

        // ═════════════════════════════════════════════════════════════════════════
        // Case 4: Blur / Lighting (Secondary)
        // ═════════════════════════════════════════════════════════════════════════
        if (sharpness < 3.5f) {
            currentState = TextFramingState.NEEDS_STEADY
            val spoken = arbitrateGuidance(TextFramingState.NEEDS_STEADY, sharpness, isDirectional = false, now = now)
            return FramingEvaluation(
                state = TextFramingState.NEEDS_STEADY,
                spokenGuidance = spoken,
                confidence = 0.50f,
                edgeMargins = edgeMargins,
                aggregateBoundingBox = aggregateBox,
                reason = "Image blur detected."
            )
        }

        if (averageLuminance < 18.0f) {
            currentState = TextFramingState.NEEDS_LIGHT
            val spoken = arbitrateGuidance(TextFramingState.NEEDS_LIGHT, averageLuminance, isDirectional = false, now = now)
            return FramingEvaluation(
                state = TextFramingState.NEEDS_LIGHT,
                spokenGuidance = spoken,
                confidence = 0.50f,
                edgeMargins = edgeMargins,
                aggregateBoundingBox = aggregateBox,
                reason = "Low lighting."
            )
        }

        // ═════════════════════════════════════════════════════════════════════════
        // Case 5: Text Framed (Silent Ready)
        // ═════════════════════════════════════════════════════════════════════════
        currentState = TextFramingState.READY
        return FramingEvaluation(
            state = TextFramingState.READY,
            spokenGuidance = null, // Silent! No "Text is ready. Hold steady."
            confidence = 1.0f,
            isFramingStable = true,
            edgeMargins = edgeMargins,
            aggregateBoundingBox = aggregateBox,
            reason = "Text framed cleanly."
        )
    }

    private fun resolveDirectionWithHysteresis(
        marginL: Float,
        marginR: Float,
        marginT: Float,
        marginB: Float,
        isClippedL: Boolean,
        isClippedR: Boolean,
        isClippedT: Boolean,
        isClippedB: Boolean
    ): TextFramingState? {
        lockedDirection?.let { locked ->
            val stillClipped = when (locked) {
                TextFramingState.NEEDS_RIGHT -> marginR < horizontalMarginExitThreshold
                TextFramingState.NEEDS_LEFT -> marginL < horizontalMarginExitThreshold
                TextFramingState.NEEDS_DOWN -> marginB < verticalMarginExitThreshold
                TextFramingState.NEEDS_UP -> marginT < verticalMarginExitThreshold
                else -> false
            }
            if (stillClipped) return locked
        }

        if (!isClippedL && !isClippedR && !isClippedT && !isClippedB) {
            lockedDirection = null
            return null
        }

        val deficitL = if (isClippedL) horizontalMarginThreshold - marginL else 0f
        val deficitR = if (isClippedR) horizontalMarginThreshold - marginR else 0f
        val deficitT = if (isClippedT) verticalMarginThreshold - marginT else 0f
        val deficitB = if (isClippedB) verticalMarginThreshold - marginB else 0f

        val maxDeficit = max(max(deficitL, deficitR), max(deficitT, deficitB))
        val candidate = when (maxDeficit) {
            deficitR -> TextFramingState.NEEDS_RIGHT
            deficitL -> TextFramingState.NEEDS_LEFT
            deficitB -> TextFramingState.NEEDS_DOWN
            else -> TextFramingState.NEEDS_UP
        }

        lockedDirection = candidate
        return candidate
    }

    private fun arbitrateGuidance(
        targetState: TextFramingState,
        currentMetric: Float,
        isDirectional: Boolean,
        now: Long
    ): String? {
        val timeSinceLast = now - lastSpokenTimeMs
        val isNewState = targetState != lastSpokenState

        if (timeSinceLast < minGuidanceCooldownMs && !isNewState) {
            return null
        }

        if (isDirectional && !isNewState) {
            val progress = currentMetric - baselineMargin
            if (progress > 0.02f) {
                // User moving correctly -> SILENCE
                baselineMargin = currentMetric
                return null
            }
        }

        if (isNewState || timeSinceLast >= minGuidanceCooldownMs) {
            lastSpokenState = targetState
            lastSpokenTimeMs = now
            baselineMargin = currentMetric
            totalGuidanceSpokenCount++
            val text = getSpokenTextForState(targetState)
            Log.d(TAG, "TEXT_FRAME_TTS: \"$text\" (#$totalGuidanceSpokenCount, state=$targetState)")
            return text
        }

        return null
    }

    fun getSpokenTextForState(state: TextFramingState): String {
        return when (state) {
            TextFramingState.SEARCHING -> "Point your camera at the text."
            TextFramingState.NEEDS_LEFT -> "Move camera left."
            TextFramingState.NEEDS_RIGHT -> "Move camera right."
            TextFramingState.NEEDS_UP -> "Move camera up."
            TextFramingState.NEEDS_DOWN -> "Move camera down."
            TextFramingState.NEEDS_CLOSER -> "Move camera closer."
            TextFramingState.NEEDS_BACK -> "Move camera back."
            TextFramingState.NEEDS_STEADY -> "Hold camera steady."
            TextFramingState.NEEDS_LIGHT -> "More light needed."
            TextFramingState.NEEDS_GLARE -> "Reduce glare."
            TextFramingState.READY -> ""
            TextFramingState.READING -> ""
        }
    }


    fun computeAggregateBoundingBox(blocks: List<TextBlockItem>): TextBoundingBox {
        if (blocks.isEmpty()) return TextBoundingBox(0f, 0f, 1f, 1f)

        var minL = 1.0f
        var minT = 1.0f
        var maxR = 0.0f
        var maxB = 0.0f

        for (b in blocks) {
            val box = b.boundingBox
            if (box.left < minL) minL = box.left
            if (box.top < minT) minT = box.top
            if (box.right > maxR) maxR = box.right
            if (box.bottom > maxB) maxB = box.bottom
        }

        return TextBoundingBox(
            left = minL.coerceIn(0f, 1f),
            top = minT.coerceIn(0f, 1f),
            right = maxR.coerceIn(0f, 1f),
            bottom = maxB.coerceIn(0f, 1f)
        )
    }

    fun getTotalGuidanceSpokenCount(): Int = totalGuidanceSpokenCount
    fun getCurrentState(): TextFramingState = currentState
}
