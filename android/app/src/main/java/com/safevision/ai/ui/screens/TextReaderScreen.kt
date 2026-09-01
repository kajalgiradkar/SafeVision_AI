package com.safevision.ai.ui.screens

import android.util.Log
import android.util.Size
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageAnalysis
import androidx.camera.core.Preview
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.automirrored.filled.MenuBook
import androidx.compose.material.icons.automirrored.filled.VolumeUp
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalLifecycleOwner
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.ContextCompat
import com.safevision.ai.BuildConfig
import com.safevision.ai.domain.textreader.*
import com.safevision.ai.ui.theme.*
import com.safevision.ai.ui.viewmodel.MainViewModel
import com.safevision.ai.ui.viewmodel.SafeVisionUiState
import java.util.concurrent.Executors

import com.safevision.ai.domain.voice.SpeechPriority

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun TextReaderScreen(
    viewModel: MainViewModel,
    uiState: SafeVisionUiState,
    onBack: () -> Unit
) {
    val context = LocalContext.current
    val lifecycleOwner = LocalLifecycleOwner.current

    val textAnalyzer = remember { TextReaderAnalyzer(context) }
    val readingState by textAnalyzer.readingState.collectAsState()
    val diagnosticState by textAnalyzer.diagnosticState.collectAsState()
    val guidanceMessage by textAnalyzer.guidanceState.collectAsState()
    val isPaused by textAnalyzer.isPaused.collectAsState()

    var activeMode by remember { mutableStateOf(ReadingMode.FULL_TEXT) }
    var cameraError by remember { mutableStateOf<String?>(null) }
    val cameraExecutor = remember { Executors.newSingleThreadExecutor() }

    LaunchedEffect(Unit) {
        textAnalyzer.isCurrentlySpeakingOcrProvider = { viewModel.voiceManager.isSpeakingOcr() }

        viewModel.voiceManager.speak(
            "Point your camera at the text.",
            flush = true,
            utteranceIdPrefix = "TEXT_READER_START",
            priority = SpeechPriority.STATUS
        )


        textAnalyzer.onSpeechAnnouncement = { textToSpeak ->
            viewModel.voiceManager.speak(
                textToSpeak,
                flush = false,
                utteranceIdPrefix = "TEXT_READER",
                priority = SpeechPriority.OCR_RESULT
            )
        }

        textAnalyzer.onGuidanceAnnouncement = { guidePrompt ->
            viewModel.voiceManager.speak(
                guidePrompt,
                flush = true,
                utteranceIdPrefix = "GUIDANCE",
                priority = SpeechPriority.IMPORTANT_GUIDANCE
            )
        }
    }



    DisposableEffect(Unit) {
        onDispose {
            textAnalyzer.release()
            cameraExecutor.shutdown()
        }
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Text & Number Reader", fontWeight = FontWeight.Bold) },
                navigationIcon = {
                    IconButton(
                        onClick = onBack,
                        modifier = Modifier.semantics { contentDescription = "Back to Main Menu" }
                    ) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = null, tint = TextPrimary)
                    }
                },
                actions = {
                    IconButton(
                        onClick = {
                            textAnalyzer.forceRead()
                        },
                        modifier = Modifier.semantics { contentDescription = "Read current text or numbers aloud immediately" }
                    ) {
                        Icon(Icons.AutoMirrored.Filled.VolumeUp, contentDescription = null, tint = AccentPrimary)
                    }
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = DarkSurface,
                    titleContentColor = TextPrimary
                )
            )
        },
        containerColor = DarkBackground
    ) { padding ->
        Box(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
        ) {
            // 1. Camera Preview Surface
            if (cameraError != null) {
                Column(
                    modifier = Modifier
                        .fillMaxSize()
                        .padding(24.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.Center
                ) {
                    Icon(Icons.Default.Warning, contentDescription = null, tint = AccentEmergency, modifier = Modifier.size(64.dp))
                    Spacer(Modifier.height(16.dp))
                    Text("Camera Unavailable", fontSize = 22.sp, fontWeight = FontWeight.Bold, color = TextPrimary)
                    Spacer(Modifier.height(8.dp))
                    Text(cameraError ?: "Please grant camera permission in settings.", fontSize = 16.sp, color = TextSecondary, textAlign = TextAlign.Center)
                }
            } else {
                AndroidView(
                    factory = { ctx ->
                        val previewView = PreviewView(ctx)
                        val cameraProviderFuture = ProcessCameraProvider.getInstance(ctx)
                        cameraProviderFuture.addListener({
                            try {
                                val cameraProvider = cameraProviderFuture.get()
                                val preview = Preview.Builder().build().also {
                                    it.setSurfaceProvider(previewView.surfaceProvider)
                                }

                                val imageAnalysis = ImageAnalysis.Builder()
                                    .setTargetResolution(Size(1280, 720))
                                    .setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST)
                                    .build()
                                    .also {
                                        it.setAnalyzer(cameraExecutor, textAnalyzer)
                                    }

                                val cameraSelector = CameraSelector.DEFAULT_BACK_CAMERA

                                cameraProvider.unbindAll()
                                cameraProvider.bindToLifecycle(
                                    lifecycleOwner,
                                    cameraSelector,
                                    preview,
                                    imageAnalysis
                                )
                                Log.d("SafeVision_OCR", "TEXT_READER_CAMERA_BOUND: 1280x720 active")
                            } catch (e: Exception) {
                                Log.e("SafeVision_OCR", "TEXT_READER_CAMERA_ERROR: ${e.message}")
                                cameraError = "Could not initialize camera: ${e.message}"
                            }
                        }, ContextCompat.getMainExecutor(ctx))
                        previewView
                    },
                    modifier = Modifier.fillMaxSize()
                )
            }

            // Developer Diagnostics Overlay (Debug Builds Only)
            if (BuildConfig.DEBUG && diagnosticState.isRunning) {
                Surface(
                    color = Color.Black.copy(alpha = 0.85f),
                    shape = RoundedCornerShape(8.dp),
                    modifier = Modifier
                        .align(Alignment.TopStart)
                        .padding(12.dp)
                ) {
                    Column(modifier = Modifier.padding(8.dp)) {
                        Text("FRAMING: ${diagnosticState.framingInstruction} (Conf: ${(diagnosticState.framingConfidence * 100).toInt()}%)", color = AccentPrimary, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                        Text("Frame: ${diagnosticState.resolution} • Rot: ${diagnosticState.rotationDegrees}°", color = Color.White, fontSize = 10.sp)
                        Text("Margins: ${diagnosticState.edgeMargins}", color = Color.LightGray, fontSize = 10.sp)
                        Text("Region: ${diagnosticState.textRegion}", color = Color.LightGray, fontSize = 10.sp)
                        Text("Quality: Sharp: ${diagnosticState.sharpnessScore.toInt()} • Bright: ${diagnosticState.brightnessScore.toInt()}", color = Color.LightGray, fontSize = 10.sp)
                        Text("OCR: \"${diagnosticState.ocrTextSnippet}\"", color = Color.Yellow, fontSize = 10.sp)
                        Text("Stable: ${readingState.formattedSpeech.take(30)}", color = AccentSuccess, fontSize = 10.sp)
                        if (diagnosticState.lastGuidanceSpoken.isNotBlank()) {
                            Text("Last Guidance: \"${diagnosticState.lastGuidanceSpoken}\"", color = Color(0xFFFFD700), fontSize = 10.sp)
                        }
                    }
                }
            }

            // Real-Time Camera Guidance Banner
            if (guidanceMessage != null) {
                Surface(
                    color = AccentWarning.copy(alpha = 0.90f),
                    shape = RoundedCornerShape(20.dp),
                    modifier = Modifier
                        .align(Alignment.TopCenter)
                        .padding(top = 16.dp)
                ) {
                    Row(
                        modifier = Modifier.padding(horizontal = 14.dp, vertical = 6.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Icon(Icons.Default.Info, contentDescription = null, tint = Color.Black, modifier = Modifier.size(16.dp))
                        Spacer(Modifier.width(6.dp))
                        Text(guidanceMessage ?: "", color = Color.Black, fontSize = 13.sp, fontWeight = FontWeight.Bold)
                    }
                }
            }


            // 2. Bottom Controls & Text Output Card
            Column(
                modifier = Modifier
                    .align(Alignment.BottomCenter)
                    .fillMaxWidth()
                    .background(DarkSurface.copy(alpha = 0.95f))
                    .padding(16.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                // Mode Toggle: [ READ TEXT ] vs [ READ NUMBERS ]
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Button(
                        onClick = {
                            activeMode = ReadingMode.FULL_TEXT
                            textAnalyzer.setMode(ReadingMode.FULL_TEXT)
                            viewModel.voiceManager.speak("Full text reading mode active.", flush = true)
                        },
                        modifier = Modifier
                            .weight(1f)
                            .height(52.dp)
                            .semantics { contentDescription = "Switch to Full Text Reading mode" },
                        shape = RoundedCornerShape(12.dp),
                        colors = ButtonDefaults.buttonColors(
                            containerColor = if (activeMode == ReadingMode.FULL_TEXT) AccentPrimary else DarkSurfaceVariant,
                            contentColor = if (activeMode == ReadingMode.FULL_TEXT) TextOnAccent else TextPrimary
                        )
                    ) {
                        Icon(Icons.AutoMirrored.Filled.MenuBook, contentDescription = null, modifier = Modifier.size(20.dp))
                        Spacer(Modifier.width(6.dp))
                        Text("READ TEXT", fontWeight = FontWeight.Bold, fontSize = 14.sp)
                    }

                    Button(
                        onClick = {
                            activeMode = ReadingMode.NUMBERS_ONLY
                            textAnalyzer.setMode(ReadingMode.NUMBERS_ONLY)
                            viewModel.voiceManager.speak("Numbers only mode active. Point at prices, phone numbers, or room numbers.", flush = true)
                        },
                        modifier = Modifier
                            .weight(1f)
                            .height(52.dp)
                            .semantics { contentDescription = "Switch to Numbers Only mode" },
                        shape = RoundedCornerShape(12.dp),
                        colors = ButtonDefaults.buttonColors(
                            containerColor = if (activeMode == ReadingMode.NUMBERS_ONLY) Color(0xFF00E5FF) else DarkSurfaceVariant,
                            contentColor = if (activeMode == ReadingMode.NUMBERS_ONLY) Color.Black else TextPrimary
                        )
                    ) {
                        Icon(Icons.Default.Pin, contentDescription = null, modifier = Modifier.size(20.dp))
                        Spacer(Modifier.width(6.dp))
                        Text("READ NUMBERS", fontWeight = FontWeight.Bold, fontSize = 14.sp)
                    }
                }

                // Recognized Text Feed Box
                val displayText = if (activeMode == ReadingMode.FULL_TEXT) {
                    readingState.fullText.ifBlank { "Point camera at printed text, sign, or document..." }
                } else {
                    if (readingState.numbers.isNotEmpty()) {
                        readingState.numbers.joinToString("\n") { "• ${it.spokenText}" }
                    } else {
                        "Point camera at prices (₹), phone numbers, room IDs, or dates..."
                    }
                }

                Card(
                    modifier = Modifier
                        .fillMaxWidth()
                        .heightIn(min = 70.dp, max = 130.dp)
                        .semantics { contentDescription = "Recognized content: $displayText" },
                    colors = CardDefaults.cardColors(containerColor = DarkBackground.copy(alpha = 0.85f)),
                    shape = RoundedCornerShape(10.dp)
                ) {
                    Column(
                        modifier = Modifier
                            .fillMaxSize()
                            .padding(10.dp)
                            .verticalScroll(rememberScrollState())
                    ) {
                        Text(
                            displayText,
                            color = if (displayText.startsWith("Point camera")) TextSecondary else Color(0xFFFFD700),
                            fontSize = 16.sp,
                            fontWeight = FontWeight.Medium
                        )
                    }
                }

                // Control Actions: [ PAUSE / RESUME ] and [ READ NOW / REPEAT ]
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    OutlinedButton(
                        onClick = {
                            val newPaused = !isPaused
                            textAnalyzer.setPaused(newPaused)
                            viewModel.voiceManager.speak(if (newPaused) "Text reading paused." else "Text reading resumed.", flush = true)
                        },
                        modifier = Modifier
                            .weight(1f)
                            .height(50.dp)
                            .semantics { contentDescription = if (isPaused) "Resume text scanning" else "Pause text scanning" },
                        shape = RoundedCornerShape(12.dp),
                        colors = ButtonDefaults.outlinedButtonColors(
                            containerColor = if (isPaused) AccentWarning.copy(alpha = 0.2f) else Color.Transparent,
                            contentColor = if (isPaused) AccentWarning else TextPrimary
                        )
                    ) {
                        Icon(if (isPaused) Icons.Default.PlayArrow else Icons.Default.Pause, contentDescription = null)
                        Spacer(Modifier.width(6.dp))
                        Text(if (isPaused) "RESUME" else "PAUSE", fontWeight = FontWeight.Bold)
                    }

                    Button(
                        onClick = {
                            textAnalyzer.forceRead()
                        },
                        modifier = Modifier
                            .weight(1f)
                            .height(50.dp)
                            .semantics { contentDescription = "Read recognized text or number aloud now" },
                        shape = RoundedCornerShape(12.dp),
                        colors = ButtonDefaults.buttonColors(
                            containerColor = AccentPrimary,
                            contentColor = TextOnAccent
                        )
                    ) {
                        Icon(Icons.Default.VolumeUp, contentDescription = null)
                        Spacer(Modifier.width(6.dp))
                        Text("READ NOW", fontWeight = FontWeight.Bold)
                    }
                }
            }
        }
    }
}
