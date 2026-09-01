package com.safevision.ai.domain.camera

data class CameraDiagnosticState(
    val isRunning: Boolean = false,
    val frameCount: Long = 0L,
    val lastFrameDurationMs: Long = 0L,
    val resolution: String = "0x0",
    val rotationDegrees: Int = 0,
    val isOcrRunning: Boolean = false,
    val ocrTextSnippet: String = "",
    val detectedCandidate: String = "",
    val confidence: Float = 0f,
    val framingInstruction: String = "SEARCHING",
    val framingConfidence: Float = 0f,
    val edgeMargins: String = "L:0 R:0 T:0 B:0",
    val textRegion: String = "",
    val sharpnessScore: Float = 0f,
    val brightnessScore: Float = 0f,
    val guidanceCount: Int = 0,
    val lastGuidanceSpoken: String = ""
)

