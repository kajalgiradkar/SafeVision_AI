package com.safevision.ai.ui.screens

import android.content.Context
import android.util.Log
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageCapture
import androidx.camera.core.ImageCaptureException
import androidx.camera.core.Preview
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ArrowBack
import androidx.compose.material.icons.filled.CameraAlt
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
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
import com.safevision.ai.ui.theme.*
import com.safevision.ai.ui.viewmodel.MainViewModel
import com.safevision.ai.ui.viewmodel.SafeVisionUiState
import java.io.File

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun CameraScreen(
    viewModel: MainViewModel,
    uiState: SafeVisionUiState,
    onBack: () -> Unit
) {
    val context = LocalContext.current
    val lifecycleOwner = LocalLifecycleOwner.current

    var imageCapture: ImageCapture? by remember { mutableStateOf(null) }
    var cameraError: String? by remember { mutableStateOf(null) }
    var localCapturing by remember { mutableStateOf(false) }

    val isAnalyzing = uiState.isAnalyzingScene || localCapturing

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Scene Understanding", fontWeight = FontWeight.Bold) },
                navigationIcon = {
                    IconButton(onClick = onBack) {
                        Icon(Icons.Default.ArrowBack, contentDescription = "Back to Main Menu", tint = TextPrimary)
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
            // 1. CameraX Preview Surface or Error State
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
                        cameraError ?: "Please grant camera permissions and restart the app.",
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

                                val capture = ImageCapture.Builder()
                                    .setCaptureMode(ImageCapture.CAPTURE_MODE_MINIMIZE_LATENCY)
                                    .build()
                                imageCapture = capture

                                val cameraSelector = CameraSelector.DEFAULT_BACK_CAMERA

                                cameraProvider.unbindAll()
                                cameraProvider.bindToLifecycle(
                                    lifecycleOwner,
                                    cameraSelector,
                                    preview,
                                    capture
                                )
                                Log.d("SafeVision_Camera", "CAMERA_PREVIEW_ACTIVE: CameraX bound to lifecycle successfully")
                            } catch (e: Exception) {
                                Log.e("SafeVision_Camera", "CAMERA_BIND_ERROR: ${e.message}")
                                cameraError = "Could not initialize camera: ${e.message}"
                            }
                        }, ContextCompat.getMainExecutor(ctx))
                        previewView
                    },
                    modifier = Modifier.fillMaxSize()
                )
            }

            // 2. Bottom Overlay for Scene Description & Action
            Column(
                modifier = Modifier
                    .align(Alignment.BottomCenter)
                    .fillMaxWidth()
                    .background(DarkSurface.copy(alpha = 0.90f))
                    .padding(20.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(16.dp)
            ) {
                // Scene Caption / Announcement Output
                val displayText = when {
                    uiState.sceneAnnouncement.isNotBlank() -> uiState.sceneAnnouncement
                    uiState.sceneCaption.isNotBlank() -> uiState.sceneCaption
                    else -> "Point camera at obstacles or path and tap DESCRIBE SCENE."
                }

                Text(
                    displayText,
                    color = if (displayText.contains("unavailable", ignoreCase = true)) AccentEmergency else TextPrimary,
                    fontSize = 18.sp,
                    fontWeight = FontWeight.SemiBold,
                    textAlign = TextAlign.Center,
                    modifier = Modifier
                        .fillMaxWidth()
                        .semantics {
                            contentDescription = "Scene description: $displayText"
                        }
                )

                // Capture Frame Button
                Button(
                    onClick = {
                        if (isAnalyzing) return@Button
                        val capture = imageCapture
                        if (capture == null) {
                            Log.w("SafeVision_Camera", "CAMERA_CAPTURE_FAILED: ImageCapture is null")
                            return@Button
                        }

                        val photoFile = File(context.cacheDir, "scene_frame_${System.currentTimeMillis()}.jpg")
                        val outputOptions = ImageCapture.OutputFileOptions.Builder(photoFile).build()

                        localCapturing = true
                        Log.d("SafeVision_Camera", "CAMERA_CAPTURE_TRIGGERED: Taking photo for analysis")

                        capture.takePicture(
                            outputOptions,
                            ContextCompat.getMainExecutor(context),
                            object : ImageCapture.OnImageSavedCallback {
                                override fun onImageSaved(output: ImageCapture.OutputFileResults) {
                                    localCapturing = false
                                    // Fast client-side resize and compression to max 640px @ 75% quality for ultra-fast transmission (<50ms)
                                    val compressedFile = compressAndResizePhoto(photoFile, context)
                                    Log.d("SafeVision_Camera", "CAMERA_FRAME_OPTIMIZED: Original ${photoFile.length() / 1024}KB -> Compressed ${compressedFile.length() / 1024}KB")
                                    viewModel.analyzeCameraFrame(compressedFile)
                                }

                                override fun onError(exc: ImageCaptureException) {
                                    localCapturing = false
                                    Log.e("SafeVision_Camera", "CAMERA_FRAME_CAPTURE_ERROR: ${exc.message}")
                                }
                            }
                        )
                    },

                    enabled = !isAnalyzing && cameraError == null,
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(72.dp)
                        .semantics { contentDescription = "Describe current scene and detect obstacles" },
                    shape = RoundedCornerShape(16.dp),
                    colors = ButtonDefaults.buttonColors(
                        containerColor = if (isAnalyzing) DarkSurfaceVariant else AccentPrimary,
                        disabledContainerColor = DarkSurfaceVariant
                    )
                ) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        if (isAnalyzing) {
                            CircularProgressIndicator(
                                modifier = Modifier.size(28.dp),
                                color = AccentPrimary,
                                strokeWidth = 3.dp
                            )
                            Spacer(Modifier.width(12.dp))
                            Text(
                                "ANALYZING SCENE...",
                                fontSize = 20.sp,
                                fontWeight = FontWeight.Bold,
                                color = TextPrimary
                            )
                        } else {
                            Icon(Icons.Default.CameraAlt, contentDescription = null, tint = TextOnAccent, modifier = Modifier.size(32.dp))
                            Spacer(Modifier.width(12.dp))
                            Text(
                                "DESCRIBE SCENE",
                                fontSize = 20.sp,
                                fontWeight = FontWeight.Bold,
                                color = TextOnAccent
                            )
                        }
                    }
                }
            }
        }
    }
}

/**
 * Fast client-side image compression & downscaling:
 * Reduces raw 12MP photos (~5MB) to max 640px JPEG (~50KB) for instant network upload (<50ms).
 */
private fun compressAndResizePhoto(sourceFile: File, context: Context, maxDimension: Int = 640, quality: Int = 75): File {
    try {
        val boundsOptions = android.graphics.BitmapFactory.Options().apply {
            inJustDecodeBounds = true
        }
        android.graphics.BitmapFactory.decodeFile(sourceFile.absolutePath, boundsOptions)

        val srcWidth = boundsOptions.outWidth
        val srcHeight = boundsOptions.outHeight
        if (srcWidth <= 0 || srcHeight <= 0) return sourceFile

        // Calculate optimal inSampleSize
        var inSampleSize = 1
        val maxSrc = maxOf(srcWidth, srcHeight)
        while (maxSrc / (inSampleSize * 2) >= maxDimension) {
            inSampleSize *= 2
        }

        val decodeOptions = android.graphics.BitmapFactory.Options().apply {
            this.inSampleSize = inSampleSize
        }
        val decodedBitmap = android.graphics.BitmapFactory.decodeFile(sourceFile.absolutePath, decodeOptions)
            ?: return sourceFile

        // Scale precisely to maxDimension
        val currentMax = maxOf(decodedBitmap.width, decodedBitmap.height)
        val finalBitmap = if (currentMax > maxDimension) {
            val scale = maxDimension.toFloat() / currentMax
            val scaledW = (decodedBitmap.width * scale).toInt()
            val scaledH = (decodedBitmap.height * scale).toInt()
            android.graphics.Bitmap.createScaledBitmap(decodedBitmap, scaledW, scaledH, true)
        } else {
            decodedBitmap
        }

        val targetFile = File(context.cacheDir, "scene_opt_${System.currentTimeMillis()}.jpg")
        java.io.FileOutputStream(targetFile).use { out ->
            finalBitmap.compress(android.graphics.Bitmap.CompressFormat.JPEG, quality, out)
            out.flush()
        }

        if (finalBitmap != decodedBitmap) {
            decodedBitmap.recycle()
        }
        finalBitmap.recycle()

        // Clean up uncompressed source
        try { sourceFile.delete() } catch (_: Exception) {}

        return targetFile
    } catch (e: Exception) {
        Log.w("SafeVision_Camera", "COMPRESSION_FALLBACK: ${e.message}")
        return sourceFile
    }
}

