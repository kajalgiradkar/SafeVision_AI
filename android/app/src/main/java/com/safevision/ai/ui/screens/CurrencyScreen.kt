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
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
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
import com.safevision.ai.domain.currency.*
import com.safevision.ai.ui.theme.*
import com.safevision.ai.ui.viewmodel.MainViewModel
import com.safevision.ai.ui.viewmodel.SafeVisionUiState
import java.util.concurrent.Executors

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun CurrencyScreen(
    viewModel: MainViewModel,
    uiState: SafeVisionUiState,
    onBack: () -> Unit
) {
    val context = LocalContext.current
    val lifecycleOwner = LocalLifecycleOwner.current

    val currencyRecognizer = remember { CurrencyRecognizer(context) }
    val currencyResult by currencyRecognizer.currencyState.collectAsState()
    val diagnosticState by currencyRecognizer.diagnosticState.collectAsState()
    val isAnalyzing by currencyRecognizer.isAnalyzing.collectAsState()

    var cameraError by remember { mutableStateOf<String?>(null) }
    val cameraExecutor = remember { Executors.newSingleThreadExecutor() }

    // Initial voice prompt when screen opens
    LaunchedEffect(Unit) {
        viewModel.speakCurrencyPrompt(
            "Currency recognition started. Point the camera at an Indian note or coin.",
            "मुद्रा पहचान शुरू हो गई है। कैमरे को किसी नोट या सिक्के पर इंगित करें।",
            "चलन ओळख सुरू झाली आहे. कॅमेरा नोट किंवा नाण्यावर धरा."
        )

        currencyRecognizer.onConfirmedAnnouncement = { confirmed ->
            val announcement = confirmed.denomination.getSpokenAnnouncement(uiState.language)
            viewModel.speakCurrencyConfirmed(announcement)
        }
    }

    DisposableEffect(Unit) {
        onDispose {
            currencyRecognizer.release()
            cameraExecutor.shutdown()
        }
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Currency Recognition", fontWeight = FontWeight.Bold) },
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
                            val announcement = if (currencyResult.denomination != CurrencyDenomination.UNKNOWN) {
                                currencyResult.denomination.getSpokenAnnouncement(uiState.language)
                            } else {
                                "No currency confirmed yet. Point camera at an Indian note or coin."
                            }
                            viewModel.speakCurrencyConfirmed(announcement)
                        },
                        modifier = Modifier.semantics { contentDescription = "Repeat current currency announcement" }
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
            // 1. CameraX Preview Surface
            if (cameraError != null) {
                Column(
                    modifier = Modifier
                        .fillMaxSize()
                        .padding(24.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.Center
                ) {
                    Icon(
                        Icons.Default.Warning,
                        contentDescription = null,
                        tint = AccentEmergency,
                        modifier = Modifier.size(64.dp)
                    )
                    Spacer(Modifier.height(16.dp))
                    Text(
                        "Camera Unavailable",
                        fontSize = 22.sp,
                        fontWeight = FontWeight.Bold,
                        color = TextPrimary
                    )
                    Spacer(Modifier.height(8.dp))
                    Text(
                        cameraError ?: "Please grant camera permissions in settings.",
                        fontSize = 16.sp,
                        color = TextSecondary,
                        textAlign = TextAlign.Center
                    )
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
                                        it.setAnalyzer(cameraExecutor, currencyRecognizer)
                                    }

                                val cameraSelector = CameraSelector.DEFAULT_BACK_CAMERA

                                cameraProvider.unbindAll()
                                cameraProvider.bindToLifecycle(
                                    lifecycleOwner,
                                    cameraSelector,
                                    preview,
                                    imageAnalysis
                                )
                                Log.d("SafeVision_Currency", "CURRENCY_CAMERA_ACTIVE: CameraX bound to lifecycle with 1280x720 analysis")
                            } catch (e: Exception) {
                                Log.e("SafeVision_Currency", "CURRENCY_CAMERA_BIND_ERROR: ${e.message}")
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
                    color = Color.Black.copy(alpha = 0.75f),
                    shape = RoundedCornerShape(8.dp),
                    modifier = Modifier
                        .align(Alignment.TopStart)
                        .padding(12.dp)
                ) {
                    Column(modifier = Modifier.padding(8.dp)) {
                        Text("DEBUG DIAGNOSTICS", color = AccentPrimary, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                        Text("Frames: #${diagnosticState.frameCount} (${diagnosticState.lastFrameDurationMs}ms)", color = Color.White, fontSize = 10.sp)
                        Text("Res: ${diagnosticState.resolution} • Rot: ${diagnosticState.rotationDegrees}°", color = Color.White, fontSize = 10.sp)
                        Text("OCR: \"${diagnosticState.ocrTextSnippet}\"", color = Color.Yellow, fontSize = 10.sp)
                        Text("Cand: ${diagnosticState.detectedCandidate} (${(diagnosticState.confidence * 100).toInt()}%)", color = AccentSuccess, fontSize = 10.sp)
                    }
                }
            }

            // 2. Bottom Currency Result Card for Visual & Accessibility Feedback
            Column(
                modifier = Modifier
                    .align(Alignment.BottomCenter)
                    .fillMaxWidth()
                    .background(DarkSurface.copy(alpha = 0.94f))
                    .padding(20.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                val denom = currencyResult.denomination
                val isRecognized = denom != CurrencyDenomination.UNKNOWN
                val isConfirmed = currencyResult.isStable

                val headerBadgeColor = when {
                    isConfirmed -> AccentSuccess
                    isRecognized -> AccentPrimary
                    else -> DarkSurfaceVariant
                }

                val headerBadgeText = when {
                    isConfirmed -> "CONFIRMED"
                    isRecognized -> "ANALYZING CANDIDATE..."
                    else -> "SCANNING FOR CURRENCY..."
                }

                // Status Chip
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    modifier = Modifier
                        .background(headerBadgeColor.copy(alpha = 0.20f), RoundedCornerShape(8.dp))
                        .padding(horizontal = 12.dp, vertical = 6.dp)
                ) {
                    Box(
                        modifier = Modifier
                            .size(10.dp)
                            .background(headerBadgeColor, CircleShape)
                    )
                    Spacer(Modifier.width(8.dp))
                    Text(
                        headerBadgeText,
                        color = headerBadgeColor,
                        fontSize = 14.sp,
                        fontWeight = FontWeight.Bold
                    )
                }

                // Main Denomination Display
                val displayLabel = if (isRecognized) denom.shortLabel else "NO CURRENCY DETECTED"
                val subtitleText = if (isRecognized) {
                    "${denom.displayName} • ${denom.colorDescription}"
                } else {
                    currencyResult.guidanceMessage ?: "Point camera at an Indian note (₹10–₹500) or coin (₹1–₹20)"
                }

                Column(
                    horizontalAlignment = Alignment.CenterHorizontally,
                    modifier = Modifier.semantics {
                        contentDescription = "Detected currency: $displayLabel. $subtitleText. Confidence: ${currencyResult.getFormattedConfidence()}"
                    }
                ) {
                    Text(
                        displayLabel,
                        color = if (isRecognized) Color(0xFFFFD700) else TextSecondary,
                        fontSize = 30.sp,
                        fontWeight = FontWeight.ExtraBold,
                        textAlign = TextAlign.Center
                    )

                    Spacer(Modifier.height(4.dp))

                    Text(
                        subtitleText,
                        color = TextPrimary,
                        fontSize = 16.sp,
                        fontWeight = FontWeight.Medium,
                        textAlign = TextAlign.Center
                    )

                    if (isRecognized) {
                        Spacer(Modifier.height(4.dp))
                        val secondaryInfo = if (currencyResult.secondaryCandidates.isNotEmpty()) {
                            " • Also visible: " + currencyResult.secondaryCandidates.joinToString(", ") { it.denomination.shortLabel }
                        } else ""

                        Text(
                            "Confidence: ${currencyResult.getFormattedConfidence()} • ${currencyResult.type.name}$secondaryInfo",
                            color = AccentSecondary,
                            fontSize = 13.sp,
                            fontWeight = FontWeight.SemiBold
                        )
                    }
                }

                // Action Controls: [ SCAN AGAIN ]
                Button(
                    onClick = {
                        currencyRecognizer.reset()
                        viewModel.speakCurrencyPrompt(
                            "Scanning reset. Point the camera at a note or coin.",
                            "स्कैन रीसेट किया गया। कैमरे को किसी नोट या सिक्के पर इंगित करें।",
                            "स्कॅन रीसेट केले. कॅमेरा नोट किंवा नाण्यावर धरा."
                        )
                    },
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(58.dp)
                        .semantics { contentDescription = "Scan again. Clears current detection and scans afresh." },
                    shape = RoundedCornerShape(14.dp),
                    colors = ButtonDefaults.buttonColors(
                        containerColor = AccentPrimary,
                        contentColor = TextOnAccent
                    )
                ) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Icon(Icons.Default.Refresh, contentDescription = null, modifier = Modifier.size(24.dp))
                        Spacer(Modifier.width(10.dp))
                        Text("SCAN AGAIN", fontSize = 18.sp, fontWeight = FontWeight.Bold)
                    }
                }
            }
        }
    }
}
