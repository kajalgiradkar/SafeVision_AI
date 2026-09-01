package com.safevision.ai.domain.textreader

import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.ColorMatrix
import android.graphics.ColorMatrixColorFilter
import android.graphics.Paint
import android.graphics.Rect
import android.graphics.RectF
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

object TextEnhancer {

    /**
     * Converts a bitmap to a high-contrast grayscale image.
     * Stretches dynamic range and boosts contrast to make faint, low-contrast, or shadow-affected
     * printed text stand out cleanly for ML Kit OCR.
     */
    fun createHighContrastGrayscaleBitmap(src: Bitmap): Bitmap {
        val width = src.width
        val height = src.height
        val output = Bitmap.createBitmap(width, height, Bitmap.Config.ARGB_8888)
        val canvas = Canvas(output)

        // 1. Convert to Luminance Grayscale + Contrast Boost (1.35x contrast, +10 brightness)
        val contrast = 1.35f
        val brightness = 10f
        val cm = ColorMatrix(
            floatArrayOf(
                0.299f * contrast, 0.587f * contrast, 0.114f * contrast, 0f, brightness,
                0.299f * contrast, 0.587f * contrast, 0.114f * contrast, 0f, brightness,
                0.299f * contrast, 0.587f * contrast, 0.114f * contrast, 0f, brightness,
                0f, 0f, 0f, 1f, 0f
            )
        )

        val paint = Paint().apply {
            colorFilter = ColorMatrixColorFilter(cm)
            isFilterBitmap = true
        }

        canvas.drawBitmap(src, 0f, 0f, paint)
        return output
    }

    /**
     * Crops a bounding box region with 15% safety padding and upscales it (1.5x - 2.0x)
     * so that small distant text or labels gain sufficient pixel density for high-accuracy OCR.
     */
    fun cropAndUpscaleRegion(
        src: Bitmap,
        normalizedRect: RectF,
        paddingFactor: Float = 0.15f,
        upscaleFactor: Float = 1.8f
    ): Bitmap? {
        val width = src.width
        val height = src.height

        val padX = normalizedRect.width() * paddingFactor
        val padY = normalizedRect.height() * paddingFactor

        val left = ((normalizedRect.left - padX) * width).toInt().coerceIn(0, width - 1)
        val top = ((normalizedRect.top - padY) * height).toInt().coerceIn(0, height - 1)
        val right = ((normalizedRect.right + padX) * width).toInt().coerceIn(left + 1, width)
        val bottom = ((normalizedRect.bottom + padY) * height).toInt().coerceIn(top + 1, height)

        val cropW = right - left
        val cropH = bottom - top

        if (cropW < 20 || cropH < 20) return null

        val cropped = Bitmap.createBitmap(src, left, top, cropW, cropH)

        val targetW = (cropW * upscaleFactor).toInt().coerceAtMost(1600)
        val targetH = (cropH * upscaleFactor).toInt().coerceAtMost(1600)

        return if (targetW > cropW && targetH > cropH) {
            Bitmap.createScaledBitmap(cropped, targetW, targetH, true)
        } else {
            cropped
        }
    }

    /**
     * Computes average luminance (0..255) and sharpness score (gradient magnitude) from bitmap.
     * Returns: Pair(avgLuminance, sharpnessScore)
     */
    fun computeLuminanceAndSharpness(bitmap: Bitmap): Pair<Float, Float> {
        val width = bitmap.width
        val height = bitmap.height
        if (width <= 0 || height <= 0) return Pair(128.0f, 10.0f)

        val sampleSize = 24
        val stepX = max(1, width / sampleSize)
        val stepY = max(1, height / sampleSize)

        var totalLum = 0.0
        var sampleCount = 0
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

        var gradientSum = 0.0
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
        return Pair(avgLum, blurScore)
    }

    /**
     * Assesses lighting, blur, and text size to provide real-time assistive guidance.
     */
    fun assessCameraQuality(bitmap: Bitmap): String? {
        val (avgLum, blurScore) = computeLuminanceAndSharpness(bitmap)

        return when {
            avgLum < 20.0f -> "More light needed."
            avgLum > 248.0f -> "Reduce glare on text."
            blurScore < 4.0f -> "Hold steady."
            else -> null
        }
    }
}

