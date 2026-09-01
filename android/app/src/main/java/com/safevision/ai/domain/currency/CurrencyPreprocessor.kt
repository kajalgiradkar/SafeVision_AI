package com.safevision.ai.domain.currency

import android.graphics.Bitmap
import android.graphics.Color
import android.graphics.RectF
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sqrt

data class FrameQualityAssessment(
    val isUsable: Boolean,
    val averageLuminance: Float,
    val blurScore: Float,
    val guidance: String? = null
)

data class ColorSignature(
    val hue: Float,        // 0..360
    val saturation: Float, // 0..1
    val brightness: Float, // 0..1
    val dominantColorRatio: Float = 1.0f
)

data class CandidateRegion(
    val rect: RectF,
    val textHint: String = "",
    val isCoinHint: Boolean = false,
    val sourceLabel: String = "AUTO_ROI"
)

object CurrencyPreprocessor {

    private const val MIN_LUMINANCE = 25.0f
    private const val MAX_LUMINANCE = 245.0f
    private const val MIN_BLUR_SCORE = 8.0f

    /**
     * Rapidly estimates whether a camera frame has sufficient lighting and sharpness
     * for currency classification.
     */
    fun assessFrameQuality(bitmap: Bitmap): FrameQualityAssessment {
        val width = bitmap.width
        val height = bitmap.height
        if (width <= 0 || height <= 0) {
            return FrameQualityAssessment(false, 0f, 0f, "Camera frame unavailable.")
        }

        val sampleSize = 32
        val stepX = max(1, width / sampleSize)
        val stepY = max(1, height / sampleSize)

        var totalLum = 0.0
        var sampleCount = 0
        var gradientSum = 0.0

        val lumGrid = Array(sampleSize) { FloatArray(sampleSize) }

        for (i in 0 until sampleSize) {
            val y = min(height - 1, i * stepY)
            for (j in 0 until sampleSize) {
                val x = min(width - 1, j * stepX)
                val pixel = bitmap.getPixel(x, y)
                val r = Color.red(pixel)
                val g = Color.green(pixel)
                val b = Color.blue(pixel)
                val lum = 0.299f * r + 0.587f * g + 0.114f * b
                lumGrid[i][j] = lum
                totalLum += lum
                sampleCount++
            }
        }

        val avgLum = (totalLum / max(1, sampleCount)).toFloat()

        var gradCount = 0
        for (i in 0 until sampleSize - 1) {
            for (j in 0 until sampleSize - 1) {
                val dx = abs(lumGrid[i][j + 1] - lumGrid[i][j])
                val dy = abs(lumGrid[i + 1][j] - lumGrid[i][j])
                gradientSum += (dx + dy)
                gradCount++
            }
        }

        val blurScore = (gradientSum / max(1, gradCount)).toFloat()
        return assessQualityMetrics(avgLum, blurScore)
    }

    fun assessQualityMetrics(avgLum: Float, blurScore: Float): FrameQualityAssessment {
        val guidance = when {
            avgLum < MIN_LUMINANCE -> "More light is needed."
            avgLum > MAX_LUMINANCE -> "Reduce glare on currency."
            blurScore < MIN_BLUR_SCORE -> "Hold the note steady."
            else -> null
        }

        val isUsable = avgLum in MIN_LUMINANCE..MAX_LUMINANCE && blurScore >= MIN_BLUR_SCORE
        return FrameQualityAssessment(
            isUsable = isUsable,
            averageLuminance = avgLum,
            blurScore = blurScore,
            guidance = guidance
        )
    }

    /**
     * Extracts localized candidate regions (ROIs) from OCR text block clusters,
     * central saliency areas, and geometric subdivisions so that banknotes and coins
     * in the same frame can be recognized independently without background pollution.
     */
    fun generateCandidateRegions(
        width: Int,
        height: Int,
        textBlocks: List<Pair<RectF, String>> = emptyList()
    ): List<CandidateRegion> {
        val candidates = mutableListOf<CandidateRegion>()

        // 1. Text-Block Anchor ROIs (Expanded to capture the full banknote containing the text)
        for ((rect, text) in textBlocks) {
            val padX = max(0.10f, rect.width() * 0.8f)
            val padY = max(0.10f, rect.height() * 0.8f)

            val expanded = RectF(
                max(0.0f, rect.left - padX),
                max(0.0f, rect.top - padY),
                min(1.0f, rect.right + padX),
                min(1.0f, rect.bottom + padY)
            )

            val isCoin = rect.width() < 0.35f && rect.height() < 0.35f &&
                    (text.trim() in listOf("1", "2", "5", "10", "20", "₹1", "₹2", "₹5", "₹10", "₹20"))

            candidates.add(
                CandidateRegion(
                    rect = expanded,
                    textHint = text,
                    isCoinHint = isCoin,
                    sourceLabel = if (isCoin) "OCR_COIN_ROI" else "OCR_NOTE_ROI"
                )
            )
        }

        // 2. Full Center Saliency Region (Center 80%)
        candidates.add(
            CandidateRegion(
                rect = RectF(0.10f, 0.10f, 0.90f, 0.90f),
                textHint = "",
                isCoinHint = false,
                sourceLabel = "CENTER_FRAME_ROI"
            )
        )

        // 3. Central Compact Region (Center 60%)
        candidates.add(
            CandidateRegion(
                rect = RectF(0.20f, 0.20f, 0.80f, 0.80f),
                textHint = "",
                isCoinHint = false,
                sourceLabel = "INNER_NOTE_ROI"
            )
        )

        // 4. Upper and Lower Split ROIs (in case coin is on top and note is below or vice-versa)
        candidates.add(
            CandidateRegion(
                rect = RectF(0.05f, 0.05f, 0.95f, 0.55f),
                textHint = "",
                isCoinHint = false,
                sourceLabel = "TOP_HALF_ROI"
            )
        )
        candidates.add(
            CandidateRegion(
                rect = RectF(0.05f, 0.45f, 0.95f, 0.95f),
                textHint = "",
                isCoinHint = false,
                sourceLabel = "BOTTOM_HALF_ROI"
            )
        )

        return candidates
    }

    /**
     * Extracts localized, adaptive dominant HSV color signature within a candidate bounding box,
     * filtering out neutral background surfaces (white paper, dark desk, grey shadows) to isolate
     * the vibrant banknote ink colors.
     */
    fun extractDominantHsv(bitmap: Bitmap, boundingBox: RectF? = null): ColorSignature {
        val width = bitmap.width
        val height = bitmap.height

        val left = if (boundingBox != null) max(0, (boundingBox.left * width).toInt()) else (width * 0.15f).toInt()
        val top = if (boundingBox != null) max(0, (boundingBox.top * height).toInt()) else (height * 0.15f).toInt()
        val right = if (boundingBox != null) min(width - 1, (boundingBox.right * width).toInt()) else (width * 0.85f).toInt()
        val bottom = if (boundingBox != null) min(height - 1, (boundingBox.bottom * height).toInt()) else (height * 0.85f).toInt()

        val roiW = max(1, right - left)
        val roiH = max(1, bottom - top)

        val sampleGrid = 28
        val stepX = max(1, roiW / sampleGrid)
        val stepY = max(1, roiH / sampleGrid)

        val hsv = FloatArray(3)
        var weightedHueX = 0.0
        var weightedHueY = 0.0
        var totalWeight = 0.0
        var totalSat = 0.0
        var totalVal = 0.0
        var totalSamples = 0
        var coloredSamples = 0

        for (i in 0 until sampleGrid) {
            val py = min(height - 1, top + i * stepY)
            for (j in 0 until sampleGrid) {
                val px = min(width - 1, left + j * stepX)
                val pixel = bitmap.getPixel(px, py)
                Color.colorToHSV(pixel, hsv)
                totalSamples++

                val hue = hsv[0]
                val sat = hsv[1]
                val value = hsv[2]

                // Filter out extreme highlights (glare) and extreme dark shadows
                if (value in 0.12f..0.98f) {
                    // Give significantly higher weight to saturated printed inks
                    val weight = sat * sat * (if (value in 0.30f..0.90f) 1.0f else 0.5f)

                    if (sat >= 0.12f) {
                        val rad = Math.toRadians(hue.toDouble())
                        weightedHueX += Math.cos(rad) * weight
                        weightedHueY += Math.sin(rad) * weight
                        totalWeight += weight
                        totalSat += sat
                        totalVal += value
                        coloredSamples++
                    }
                }
            }
        }

        if (totalWeight <= 0.001 || coloredSamples == 0) {
            return ColorSignature(0f, 0.05f, 0.5f, 0.0f)
        }

        var meanHue = Math.toDegrees(Math.atan2(weightedHueY, weightedHueX)).toFloat()
        if (meanHue < 0) meanHue += 360f

        val meanSat = (totalSat / coloredSamples).toFloat()
        val meanVal = (totalVal / coloredSamples).toFloat()
        val colorRatio = (coloredSamples.toFloat() / max(1, totalSamples))

        return ColorSignature(meanHue, meanSat, meanVal, colorRatio)
    }

    /**
     * Estimates circularity and aspect ratio for discriminating between coins and notes.
     */
    fun estimateGeometry(width: Int, height: Int, boundingBox: RectF?): Pair<Float, Boolean> {
        val aspect = if (boundingBox != null) {
            val bw = abs(boundingBox.width() * width)
            val bh = abs(boundingBox.height() * height)
            if (bh > 0) bw / bh else 1.0f
        } else {
            if (height > 0) width.toFloat() / height.toFloat() else 1.0f
        }

        val isCircular = aspect in 0.80f..1.25f
        return Pair(aspect, isCircular)
    }
}
