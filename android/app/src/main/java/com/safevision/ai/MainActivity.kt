package com.safevision.ai

import android.Manifest
import android.content.pm.PackageManager
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.activity.viewModels
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.Surface
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.core.content.ContextCompat
import com.safevision.ai.ui.screens.*
import com.safevision.ai.ui.theme.DarkBackground
import com.safevision.ai.ui.theme.SafeVisionAITheme
import com.safevision.ai.ui.viewmodel.MainViewModel

class MainActivity : ComponentActivity() {

    private val viewModel: MainViewModel by viewModels()

    private val permissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions()
    ) { permissions ->
        val fineLocationGranted = permissions[Manifest.permission.ACCESS_FINE_LOCATION] ?: false
        val coarseLocationGranted = permissions[Manifest.permission.ACCESS_COARSE_LOCATION] ?: false
        val cameraGranted = permissions[Manifest.permission.CAMERA] ?: false
        val audioGranted = permissions[Manifest.permission.RECORD_AUDIO] ?: false

        android.util.Log.i(
            "SafeVision_NAV",
            "[STAGE 7/15] LOCATION_PERMISSION_STATUS: fineGranted=$fineLocationGranted, coarseGranted=$coarseLocationGranted, cameraGranted=$cameraGranted, audioGranted=$audioGranted"
        )

        if (fineLocationGranted || cameraGranted || audioGranted) {
            viewModel.speakCurrentLocation()
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        com.safevision.ai.data.api.ApiClient.init(this)

        checkAndRequestPermissions()
        handleIntent(intent)

        setContent {
            SafeVisionAITheme {
                Surface(
                    modifier = Modifier.fillMaxSize(),
                    color = DarkBackground
                ) {
                    val uiState by viewModel.uiState.collectAsState()

                    when (uiState.currentScreen) {
                        "MAIN" -> MainScreen(
                            viewModel = viewModel,
                            uiState = uiState,
                            onNavigateToCamera = { viewModel.navigateToScreen("CAMERA") },
                            onNavigateToCurrency = { viewModel.navigateToScreen("CURRENCY") },
                            onNavigateToTextReader = { viewModel.navigateToScreen("TEXT_READER") },
                            onNavigateToNavigation = { viewModel.navigateToScreen("NAVIGATION") },
                            onNavigateToEmergency = { viewModel.triggerEmergency() }
                        )
                        "NAVIGATION" -> NavigationScreen(
                            viewModel = viewModel,
                            uiState = uiState,
                            onBack = { viewModel.navigateToScreen("MAIN") }
                        )
                        "EMERGENCY" -> EmergencyScreen(
                            viewModel = viewModel,
                            uiState = uiState,
                            onBack = { viewModel.navigateToScreen("MAIN") }
                        )
                        "CAMERA" -> CameraScreen(
                            viewModel = viewModel,
                            uiState = uiState,
                            onBack = { viewModel.navigateToScreen("MAIN") }
                        )
                        "CURRENCY" -> CurrencyScreen(
                            viewModel = viewModel,
                            uiState = uiState,
                            onBack = { viewModel.navigateToScreen("MAIN") }
                        )
                        "TEXT_READER" -> TextReaderScreen(
                            viewModel = viewModel,
                            uiState = uiState,
                            onBack = { viewModel.navigateToScreen("MAIN") }
                        )
                    }
                }
            }
        }
    }

    private fun checkAndRequestPermissions() {
        val permissions = arrayOf(
            Manifest.permission.CAMERA,
            Manifest.permission.RECORD_AUDIO,
            Manifest.permission.ACCESS_FINE_LOCATION,
            Manifest.permission.ACCESS_COARSE_LOCATION
        )

        val ungranted = permissions.filter {
            ContextCompat.checkSelfPermission(this, it) != PackageManager.PERMISSION_GRANTED
        }

        val fineGranted = ContextCompat.checkSelfPermission(this, Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED
        val coarseGranted = ContextCompat.checkSelfPermission(this, Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED

        android.util.Log.i(
            "SafeVision_NAV",
            "[STAGE 7/15] INITIAL_LOCATION_PERMISSION_CHECK: fineLocationGranted=$fineGranted, coarseLocationGranted=$coarseGranted, ungrantedCount=${ungranted.size}"
        )

        if (ungranted.isNotEmpty()) {
            permissionLauncher.launch(ungranted.toTypedArray())
        }
    }

    override fun onNewIntent(intent: android.content.Intent) {
        super.onNewIntent(intent)
        handleIntent(intent)
    }

    private fun handleIntent(intent: android.content.Intent?) {
        val screen = intent?.getStringExtra("screen")
        if (!screen.isNullOrBlank()) {
            viewModel.navigateToScreen(screen.trim())
        }
        val dest = intent?.getStringExtra("destination")
        if (!dest.isNullOrBlank()) {
            viewModel.startNavigationTo(dest.trim())
        }
    }

}
