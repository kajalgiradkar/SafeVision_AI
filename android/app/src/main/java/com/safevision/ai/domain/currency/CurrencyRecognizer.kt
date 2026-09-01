package com.safevision.ai.domain.currency

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Matrix
import android.graphics.RectF
import android.util.Log
import androidx.annotation.OptIn
import androidx.camera.core.ExperimentalGetImage
import androidx.camera.core.ImageAnalysis
import androidx.camera.core.ImageProxy
import com.google.mlkit.vision.common.InputImage
import com.google.mlkit.vision.text.TextRecognition
import com.google.mlkit.vision.text.TextRecognizer
import com.google.mlkit.vision.text.latin.TextRecognizerOptions
import com.safevision.ai.domain.camera.CameraDiagnosticState
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicLong

class CurrencyRecognizer(
    private val context: Context,
    private val frameThrottleMs: Long = 250L // ~4 fps for optimal live performance
) : ImageAnalysis.Analyzer {

    companion object {
        private const val TAG_CURRENCY = "SafeVision_Currency"
    }

    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Default)
    private val temporalFilter = CurrencyTemporalFilter(
        windowSize = 4,
        minObservationsRequired = 2,
        minConfidenceThreshold = 0.60f,
        speechCooldownMs = 3500L
    )

    private val _currencyState = MutableStateFlow(CurrencyResult())
    val currencyState: StateFlow<CurrencyResult> = _currencyState.asStateFlow()

    private val _diagnosticState = MutableStateFlow(CameraDiagnosticState())
    val diagnosticState: StateFlow<CameraDiagnosticState> = _diagnosticState.asStateFlow()

    private val _isAnalyzing = MutableStateFlow(false)
    val isAnalyzing: StateFlow<Boolean> = _isAnalyzing.asStateFlow()

    var onConfirmedAnnouncement: ((CurrencyResult) -> Unit)? = null

    private var lastAnalyzedTimestamp: Long = 0L
    private val isProcessingFrame = AtomicBoolean(false)
    private val totalFrameCount = AtomicLong(0L)

    private var textRecognizer: TextRecognizer? = null

    init {
        try {
            textRecognizer = TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS)
            Log.d(TAG_CURRENCY, "CURRENCY_RECOGNIZER_INIT: On-device ML Kit TextRecognizer initialized successfully")
        } catch (e: Exception) {
            Log.e(TAG_CURRENCY, "CURRENCY_MLKIT_INIT_ERROR: ${e.message}", e)
        }
    }

    @OptIn(ExperimentalGetImage::class)
    override fun analyze(imageProxy: ImageProxy) {
        val frameNum = totalFrameCount.incrementAndGet()
        val now = System.currentTimeMillis()

        Log.v(TAG_CURRENCY, "CURRENCY_FRAME_RECEIVED: frame=#$frameNum, format=${imageProxy.format}, res=${imageProxy.width}x${imageProxy.height}, rot=${imageProxy.imageInfo.rotationDegrees}")

        // Frame rate throttling & concurrency guard
        if (now - lastAnalyzedTimestamp < frameThrottleMs || isProcessingFrame.get()) {
            imageProxy.close()
            return
        }

        if (!isProcessingFrame.compareAndSet(false, true)) {
            imageProxy.close()
            return
        }

        val frameStartTime = System.currentTimeMillis()
        lastAnalyzedTimestamp = now
        _isAnalyzing.value = true

        val rotationDegrees = imageProxy.imageInfo.rotationDegrees
        val imgFormat = imageProxy.format
        val imgWidth = imageProxy.width
        val imgHeight = imageProxy.height

        Log.d(TAG_CURRENCY, "CURRENCY_IMAGE_FORMAT: format=$imgFormat, width=$imgWidth, height=$imgHeight")
        Log.d(TAG_CURRENCY, "CURRENCY_ROTATION: degrees=$rotationDegrees")

        // 1. Convert ImageProxy to upright Rotated Bitmap and close ImageProxy immediately
        val uprightBitmap = try {
            val rawBmp = imageProxy.toBitmap()
            if (rotationDegrees != 0) {
                val matrix = Matrix().apply { postRotate(rotationDegrees.toFloat()) }
                Bitmap.createBitmap(rawBmp, 0, 0, rawBmp.width, rawBmp.height, matrix, true)
            } else {
                rawBmp
            }
        } catch (e: Exception) {
            Log.e(TAG_CURRENCY, "CURRENCY_BITMAP_CONVERT_FAILED: ${e.message}", e)
            null
        } finally {
            imageProxy.close()
        }

        if (uprightBitmap == null) {
            isProcessingFrame.set(false)
            _isAnalyzing.value = false
            return
        }

        val bmpW = uprightBitmap.width.toFloat()
        val bmpH = uprightBitmap.height.toFloat()

        _diagnosticState.value = _diagnosticState.value.copy(
            isRunning = true,
            frameCount = frameNum,
            resolution = "${uprightBitmap.width}x${uprightBitmap.height}",
            rotationDegrees = rotationDegrees,
            isOcrRunning = true
        )

        val recognizer = textRecognizer
        if (recognizer == null) {
            Log.w(TAG_CURRENCY, "CURRENCY_NO_OCR_CLIENT: Running visual-only fallback")
            processVisualOnly(uprightBitmap, frameStartTime)
            return
        }

        Log.d(TAG_CURRENCY, "CURRENCY_OCR_START: Submitting InputImage fromBitmap to ML Kit")
        val inputImage = InputImage.fromBitmap(uprightBitmap, 0)

        recognizer.process(inputImage)
            .addOnSuccessListener { visionText ->
                scope.launch {
                    try {
                        val ocrText = visionText.text
                        Log.d(TAG_CURRENCY, "CURRENCY_OCR_TEXT: text='${ocrText.replace("\n", " ")}', blocks=${visionText.textBlocks.size}")

                        val textBlocks = visionText.textBlocks.mapNotNull { block ->
                            block.boundingBox?.let { box ->
                                val normRect = RectF(
                                    (box.left.toFloat() / bmpW).coerceIn(0f, 1f),
                                    (box.top.toFloat() / bmpH).coerceIn(0f, 1f),
                                    (box.right.toFloat() / bmpW).coerceIn(0f, 1f),
                                    (box.bottom.toFloat() / bmpH).coerceIn(0f, 1f)
                                )
                                Pair(normRect, block.text)
                            }
                        }

                        Log.d(TAG_CURRENCY, "CURRENCY_PREPROCESS_START: Generating candidate ROIs from ${textBlocks.size} text blocks")
                        val rawResult = CurrencyDetector.classifyCurrency(
                            bitmap = uprightBitmap,
                            rawOcrText = ocrText,
                            textBlocks = textBlocks
                        )

                        val duration = System.currentTimeMillis() - frameStartTime

                        if (rawResult.denomination != CurrencyDenomination.UNKNOWN) {
                            Log.i(TAG_CURRENCY, "CURRENCY_CANDIDATE_FOUND: denom=${rawResult.denomination.displayName}, conf=${rawResult.getFormattedConfidence()}, roi=${rawResult.visualEvidence?.roiSource}")
                        } else {
                            Log.d(TAG_CURRENCY, "CURRENCY_NO_RESULT: reason=${rawResult.guidanceMessage ?: "Insufficient evidence"}")
                        }

                        val (stabilizedResult, shouldSpeak) = temporalFilter.processFrame(rawResult)
                        _currencyState.value = stabilizedResult

                        _diagnosticState.value = CameraDiagnosticState(
                            isRunning = true,
                            frameCount = frameNum,
                            lastFrameDurationMs = duration,
                            resolution = "${uprightBitmap.width}x${uprightBitmap.height}",
                            rotationDegrees = rotationDegrees,
                            isOcrRunning = false,
                            ocrTextSnippet = if (ocrText.isNotBlank()) ocrText.take(40).replace("\n", " ") else "[NO TEXT]",
                            detectedCandidate = stabilizedResult.denomination.shortLabel,
                            confidence = stabilizedResult.confidence
                        )

                        Log.d(TAG_CURRENCY, "CURRENCY_RESULT: denom=${stabilizedResult.denomination.shortLabel}, stable=${stabilizedResult.isStable}, shouldSpeak=$shouldSpeak, latency=${duration}ms")

                        if (shouldSpeak) {
                            Log.i(TAG_CURRENCY, "TTS_CURRENCY_ANNOUNCE: '${stabilizedResult.denomination.displayName}'")
                            onConfirmedAnnouncement?.invoke(stabilizedResult)
                        }
                    } catch (e: Exception) {
                        Log.e(TAG_CURRENCY, "CURRENCY_CLASSIFY_EXCEPTION: ${e.message}", e)
                    } finally {
                        isProcessingFrame.set(false)
                        _isAnalyzing.value = false
                    }
                }
            }
            .addOnFailureListener { e ->
                Log.e(TAG_CURRENCY, "CURRENCY_OCR_FAILED: ${e.message}", e)
                scope.launch {
                    processVisualOnly(uprightBitmap, frameStartTime)
                }
            }
    }

    private fun processVisualOnly(bitmap: Bitmap, frameStartTime: Long) {
        try {
            val rawResult = CurrencyDetector.classifyCurrency(
                bitmap = bitmap,
                rawOcrText = ""
            )
            val duration = System.currentTimeMillis() - frameStartTime
            val (stabilizedResult, shouldSpeak) = temporalFilter.processFrame(rawResult)
            _currencyState.value = stabilizedResult

            _diagnosticState.value = CameraDiagnosticState(
                isRunning = true,
                frameCount = totalFrameCount.get(),
                lastFrameDurationMs = duration,
                resolution = "${bitmap.width}x${bitmap.height}",
                rotationDegrees = 0,
                isOcrRunning = false,
                ocrTextSnippet = "[OCR OFF]",
                detectedCandidate = stabilizedResult.denomination.shortLabel,
                confidence = stabilizedResult.confidence
            )

            if (shouldSpeak) {
                onConfirmedAnnouncement?.invoke(stabilizedResult)
            }
        } catch (e: Exception) {
            Log.e(TAG_CURRENCY, "CURRENCY_VISUAL_ONLY_EXCEPTION: ${e.message}", e)
        } finally {
            isProcessingFrame.set(false)
            _isAnalyzing.value = false
        }
    }

    fun reset() {
        temporalFilter.reset()
        _currencyState.value = CurrencyResult()
    }

    fun release() {
        try {
            textRecognizer?.close()
        } catch (_: Exception) {}
        textRecognizer = null
        temporalFilter.reset()
        Log.d(TAG_CURRENCY, "CURRENCY_RECOGNIZER_RELEASED")
    }
}
