package com.safevision.ai.domain.textreader

import android.content.Context
import android.util.Log
import androidx.annotation.OptIn
import androidx.camera.core.ExperimentalGetImage
import androidx.camera.core.ImageAnalysis
import androidx.camera.core.ImageProxy
import com.google.mlkit.vision.common.InputImage
import com.google.mlkit.vision.text.Text
import com.google.mlkit.vision.text.TextRecognition
import com.google.mlkit.vision.text.TextRecognizer
import com.google.mlkit.vision.text.latin.TextRecognizerOptions
import com.safevision.ai.domain.camera.CameraDiagnosticState
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import java.nio.ByteBuffer
import java.util.Locale
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicLong

class TextReaderAnalyzer(
    private val context: Context,
    private val frameThrottleMs: Long = 100L // ~10 fps target for real-time OCR
) : ImageAnalysis.Analyzer {

    companion object {
        private const val TAG_OCR = "SafeVision_OCR"
        private const val TAG_FRAMING = "SafeVision_Framing"
    }

    private val framingGuide = TextFramingGuide(
        horizontalMarginThreshold = 0.08f,
        horizontalMarginExitThreshold = 0.12f,
        verticalMarginThreshold = 0.08f,
        verticalMarginExitThreshold = 0.12f,
        minTextAreaRatio = 0.020f,
        maxTextAreaRatio = 0.90f,
        minGuidanceCooldownMs = 4500L,
        stallBeforeGuidanceMs = 3000L
    )

    private val progressiveConsensus = TextTemporalConsensus(
        windowSize = 3,
        duplicateTokenWindow = 60
    )

    private val _readingState = MutableStateFlow(TextReadingResult())
    val readingState: StateFlow<TextReadingResult> = _readingState.asStateFlow()

    private val _framingState = MutableStateFlow(FramingEvaluation())
    val framingState: StateFlow<FramingEvaluation> = _framingState.asStateFlow()

    private val _diagnosticState = MutableStateFlow(CameraDiagnosticState())
    val diagnosticState: StateFlow<CameraDiagnosticState> = _diagnosticState.asStateFlow()

    private val _guidanceState = MutableStateFlow<String?>(null)
    val guidanceState: StateFlow<String?> = _guidanceState.asStateFlow()

    private val _isProcessing = MutableStateFlow(false)
    val isProcessing: StateFlow<Boolean> = _isProcessing.asStateFlow()

    private val _isPaused = MutableStateFlow(false)
    val isPaused: StateFlow<Boolean> = _isPaused.asStateFlow()

    private var activeMode: ReadingMode = ReadingMode.FULL_TEXT
    var onSpeechAnnouncement: ((String) -> Unit)? = null
    var onGuidanceAnnouncement: ((String) -> Unit)? = null
    var isCurrentlySpeakingOcrProvider: (() -> Boolean)? = null

    private var lastProcessedTimestamp: Long = 0L
    private val isBusy = AtomicBoolean(false)
    private val totalFrameCount = AtomicLong(0L)
    private var firstResultLogged = false
    private var sessionStartTimeMs: Long = System.currentTimeMillis()

    private var textRecognizer: TextRecognizer? = null

    init {
        try {
            textRecognizer = TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS)
            Log.d(TAG_OCR, "OCR_INIT: ML Kit zero-copy TextRecognizer initialized")
        } catch (e: Exception) {
            Log.e(TAG_OCR, "OCR_INIT_ERROR: ${e.message}", e)
        }
    }

    fun setMode(mode: ReadingMode) {
        activeMode = mode
        framingGuide.reset()
        progressiveConsensus.reset()
        _readingState.value = TextReadingResult(readingMode = mode)
        sessionStartTimeMs = System.currentTimeMillis()
        firstResultLogged = false
        Log.d(TAG_OCR, "OCR_MODE_CHANGED: mode=$mode")
    }

    fun setPaused(paused: Boolean) {
        _isPaused.value = paused
        if (paused) {
            framingGuide.reset()
        }
        Log.d(TAG_OCR, "OCR_PAUSED: paused=$paused")
    }

    fun resetFraming() {
        framingGuide.reset()
        progressiveConsensus.reset()
        sessionStartTimeMs = System.currentTimeMillis()
        firstResultLogged = false
    }

    @OptIn(ExperimentalGetImage::class)
    override fun analyze(imageProxy: ImageProxy) {
        val frameNum = totalFrameCount.incrementAndGet()
        val now = System.currentTimeMillis()

        if (_isPaused.value || (now - lastProcessedTimestamp < frameThrottleMs)) {
            imageProxy.close()
            return
        }

        if (!isBusy.compareAndSet(false, true)) {
            Log.d(TAG_OCR, "OCR_SKIPPED_STALE_FRAME: #$frameNum (pipeline busy)")
            imageProxy.close()
            return
        }

        val frameStartTime = System.currentTimeMillis()
        lastProcessedTimestamp = now
        _isProcessing.value = true

        val mediaImage = imageProxy.image
        if (mediaImage == null) {
            imageProxy.close()
            isBusy.set(false)
            _isProcessing.value = false
            return
        }

        val rotationDegrees = imageProxy.imageInfo.rotationDegrees
        val imgWidth = imageProxy.width
        val imgHeight = imageProxy.height

        Log.d(TAG_OCR, "OCR_FRAME_RECEIVED: #$frameNum, size=${imgWidth}x${imgHeight}, rot=$rotationDegrees°")

        // Fast zero-copy Y-plane luminance computation
        val avgLum = computeFastLuminance(imageProxy.planes[0].buffer)

        val recognizer = textRecognizer
        if (recognizer == null) {
            Log.e(TAG_OCR, "OCR_MLKIT_FAILURE: textRecognizer is null")
            imageProxy.close()
            isBusy.set(false)
            _isProcessing.value = false
            return
        }

        val inputImage = InputImage.fromMediaImage(mediaImage, rotationDegrees)
        val mlkitStart = System.currentTimeMillis()
        Log.d(TAG_OCR, "OCR_MLKIT_START: InputImage from MediaImage (rot=$rotationDegrees°)")

        recognizer.process(inputImage)
            .addOnSuccessListener { visionText ->
                val mlkitDuration = System.currentTimeMillis() - mlkitStart
                processOcrSuccess(visionText, inputImage.width, inputImage.height, avgLum, frameStartTime, frameNum, mlkitDuration, now)
            }
            .addOnFailureListener { e ->
                Log.e(TAG_OCR, "OCR_MLKIT_FAILURE: ${e.message}", e)
            }
            .addOnCompleteListener {
                imageProxy.close()
                isBusy.set(false)
                _isProcessing.value = false
            }
    }

    private fun processOcrSuccess(
        visionText: Text,
        frameWidth: Int,
        frameHeight: Int,
        avgLum: Float,
        frameStartTime: Long,
        frameNum: Long,
        mlkitDuration: Long,
        now: Long
    ) {
        val rawText = visionText.text
        val quality = progressiveConsensus.scoreTextQuality(rawText)
        val isActivelyReading = isCurrentlySpeakingOcrProvider?.invoke() ?: false

        Log.d(TAG_OCR, "OCR_MLKIT_SUCCESS: Duration=${mlkitDuration}ms, Blocks=${visionText.textBlocks.size}, Text length=${rawText.length}, quality=$quality")

        val bmpW = frameWidth.toFloat()
        val bmpH = frameHeight.toFloat()

        val blocks = visionText.textBlocks.map { block ->
            val box = block.boundingBox
            val normRect = if (box != null && bmpW > 0 && bmpH > 0) {
                TextBoundingBox(
                    left = (box.left.toFloat() / bmpW).coerceIn(0f, 1f),
                    top = (box.top.toFloat() / bmpH).coerceIn(0f, 1f),
                    right = (box.right.toFloat() / bmpW).coerceIn(0f, 1f),
                    bottom = (box.bottom.toFloat() / bmpH).coerceIn(0f, 1f)
                )
            } else {
                TextBoundingBox(0f, 0f, 1f, 1f)
            }
            TextBlockItem(text = block.text, boundingBox = normRect)
        }

        val fullCleanText = TextProcessor.cleanAndFormatFullText(blocks)
        val extractedNumbers = TextProcessor.extractNumbers(rawText, blocks)

        // 1. Fast Progressive OCR Reading & Deduplication
        val progResult = progressiveConsensus.addFrameObservation(
            rawText = fullCleanText,
            numbers = extractedNumbers,
            mode = activeMode,
            now = now
        )

        _readingState.value = progResult.readingResult

        // 2. Speech Dispatch: Speak progressive delta IMMEDIATELY
        if (progResult.shouldSpeak && progResult.speechDelta != null) {
            val speechText = progResult.speechDelta
            val totalLatency = System.currentTimeMillis() - frameStartTime
            if (!firstResultLogged) {
                firstResultLogged = true
                val sessionLatency = System.currentTimeMillis() - sessionStartTimeMs
                Log.i(TAG_OCR, "OCR_FIRST_RESULT_MS: ${sessionLatency}ms (frameLatency=${totalLatency}ms)")
            }
            Log.i(TAG_OCR, "OCR_TTS_START: \"$speechText\" (len=${speechText.length}, conf=$quality, latency=${totalLatency}ms)")
            onSpeechAnnouncement?.invoke(speechText)
        }

        // 3. Camera Framing Evaluation (Quiet, Rare)
        val hasRecentlyRead = progressiveConsensus.hasRecentlyReadText(now, 3000L)
        val framingEval = framingGuide.evaluateFrame(
            blocks = blocks,
            sharpness = 10.0f,
            averageLuminance = avgLum,
            isActivelyReading = isActivelyReading,
            hasRecentlyReadText = hasRecentlyRead,
            now = now
        )

        _framingState.value = framingEval
        _guidanceState.value = framingEval.spokenGuidance

        // 4. Dispatch Rare Guidance Prompt (only when triggered)
        if (framingEval.spokenGuidance != null) {
            Log.i(TAG_FRAMING, "TEXT_FRAME_TTS: \"${framingEval.spokenGuidance}\"")
            onGuidanceAnnouncement?.invoke(framingEval.spokenGuidance)
        }

        val totalDuration = System.currentTimeMillis() - frameStartTime
        Log.d(TAG_OCR, "OCR_PROCESSING_MS: ${totalDuration}ms")

        val margins = framingEval.edgeMargins
        val marginStr = String.format(Locale.US, "L:%.2f R:%.2f T:%.2f B:%.2f", margins.left, margins.right, margins.top, margins.bottom)
        val regionStr = framingEval.aggregateBoundingBox?.let {
            String.format(Locale.US, "x:%.2f y:%.2f w:%.2f h:%.2f", it.left, it.top, it.right - it.left, it.bottom - it.top)
        } ?: "none"

        _diagnosticState.value = CameraDiagnosticState(
            isRunning = true,
            frameCount = frameNum,
            lastFrameDurationMs = totalDuration,
            resolution = "${frameWidth}x${frameHeight}",
            rotationDegrees = 0,
            isOcrRunning = true,
            ocrTextSnippet = if (fullCleanText.isNotBlank()) fullCleanText.take(45) else "[NO TEXT]",
            detectedCandidate = if (activeMode == ReadingMode.FULL_TEXT) "${blocks.size} blocks" else "${extractedNumbers.size} numbers",
            confidence = quality,
            framingInstruction = framingEval.state.name,
            framingConfidence = framingEval.confidence,
            edgeMargins = marginStr,
            textRegion = regionStr,
            sharpnessScore = 10.0f,
            brightnessScore = avgLum,
            guidanceCount = framingGuide.getTotalGuidanceSpokenCount(),
            lastGuidanceSpoken = framingEval.spokenGuidance ?: _diagnosticState.value.lastGuidanceSpoken
        )
    }

    private fun computeFastLuminance(yBuffer: ByteBuffer): Float {
        val remaining = yBuffer.remaining()
        if (remaining == 0) return 128.0f
        val step = (remaining / 100).coerceAtLeast(1)
        var sum = 0L
        var count = 0
        var pos = 0
        while (pos < remaining) {
            val lum = yBuffer.get(pos).toInt() and 0xFF
            sum += lum
            count++
            pos += step
        }
        return if (count > 0) sum.toFloat() / count else 128.0f
    }

    fun forceRead() {
        val current = _readingState.value
        val spoken = when {
            activeMode == ReadingMode.FULL_TEXT -> {
                if (current.fullText.isNotBlank()) {
                    current.fullText
                } else {
                    "No clear text detected. Point the camera at text."
                }
            }
            else -> {
                if (current.numbers.isNotEmpty()) {
                    current.numbers.joinToString(". ") { it.spokenText }
                } else {
                    "No clear numbers detected. Point the camera at numbers."
                }
            }
        }

        Log.i(TAG_OCR, "OCR_MANUAL_READ: \"$spoken\"")
        onSpeechAnnouncement?.invoke(spoken)
    }

    fun release() {
        try {
            textRecognizer?.close()
        } catch (_: Exception) {}
        textRecognizer = null
        framingGuide.reset()
        progressiveConsensus.reset()
        Log.d(TAG_OCR, "OCR_RELEASED")
    }
}
