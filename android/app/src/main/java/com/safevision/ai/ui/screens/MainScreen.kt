package com.safevision.ai.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.safevision.ai.core.config.AppConfig
import com.safevision.ai.core.network.NetworkStatus
import com.safevision.ai.core.network.NetworkTransport
import com.safevision.ai.data.model.AppLanguage
import com.safevision.ai.data.model.GpsQuality
import com.safevision.ai.data.model.GpsReadinessState
import com.safevision.ai.data.model.LocationProviderType
import com.safevision.ai.data.model.NavigationState
import com.safevision.ai.ui.theme.*
import com.safevision.ai.ui.viewmodel.MainViewModel
import com.safevision.ai.ui.viewmodel.SafeVisionUiState

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun MainScreen(
    viewModel: MainViewModel,
    uiState: SafeVisionUiState,
    onNavigateToCamera: () -> Unit,
    onNavigateToNavigation: () -> Unit,
    onNavigateToEmergency: () -> Unit,
    onNavigateToCurrency: () -> Unit = {},
    onNavigateToTextReader: () -> Unit = {}
) {
    var showLanguageDialog by remember { mutableStateOf(false) }
    var showDiagnosticsDialog by remember { mutableStateOf(false) }
    var textDestinationInput by remember { mutableStateOf("") }
    var showDestinationDialog by remember { mutableStateOf(false) }

    Scaffold(
        topBar = {
            TopAppBar(
                title = {
                    Text(
                        "SafeVision AI",
                        style = MaterialTheme.typography.titleLarge,
                        fontWeight = FontWeight.Bold
                    )
                },
                actions = {
                    // User Account / Profile Button
                    IconButton(
                        onClick = { viewModel.showUserProfileDialog(true) },
                        modifier = Modifier.semantics {
                            contentDescription = if (uiState.userProfile.fullName.isNotBlank()) {
                                "User Account: ${uiState.userProfile.fullName}"
                            } else {
                                "Set up User Account"
                            }
                        }
                    ) {
                        Icon(
                            Icons.Default.AccountCircle,
                            contentDescription = null,
                            tint = if (uiState.userProfile.fullName.isNotBlank()) AccentPrimary else AccentWarning
                        )
                    }
                    // Language Selection Button
                    IconButton(
                        onClick = { showLanguageDialog = true },
                        modifier = Modifier.semantics {
                            contentDescription = "Change Language. Current is ${uiState.language.displayName}"
                        }
                    ) {
                        Icon(
                            Icons.Default.Language,
                            contentDescription = null,
                            tint = AccentPrimary
                        )
                    }
                    // System Diagnostics Button
                    IconButton(
                        onClick = { showDiagnosticsDialog = true },
                        modifier = Modifier.semantics {
                            contentDescription = "System Diagnostics and Network Configuration."
                        }
                    ) {
                        Icon(
                            Icons.Default.Settings,
                            contentDescription = null,
                            tint = if (uiState.backendConnected) AccentSuccess else AccentEmergency
                        )
                    }
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = DarkSurface,
                    titleContentColor = TextPrimary
                )
            )
        },
        floatingActionButton = {
            // Voice Microphone FAB
            LargeFloatingActionButton(
                onClick = {
                    if (uiState.isListening) {
                        viewModel.stopListening()
                    } else {
                        viewModel.startListening()
                    }
                },
                containerColor = if (uiState.isListening) AccentEmergency else AccentPrimary,
                contentColor = TextOnAccent,
                modifier = Modifier
                    .size(80.dp)
                    .semantics {
                        contentDescription = if (uiState.isListening) "Listening for voice command. Tap to stop." else "Tap to speak voice command."
                    }
            ) {
                Icon(
                    if (uiState.isListening) Icons.Default.MicOff else Icons.Default.Mic,
                    contentDescription = null,
                    modifier = Modifier.size(40.dp)
                )
            }
        },
        containerColor = DarkBackground
    ) { padding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .padding(16.dp)
                .verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(16.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            // 1. Status Bar (GPS Quality, Language, Reactive Network Status)
            StatusCard(uiState, onRetryBackend = { viewModel.checkBackendHealth() }, onOpenDiagnostics = { showDiagnosticsDialog = true })

            // 2. Accessible Button 1: [ START CAMERA / SCENE UNDERSTANDING ]
            Button(
                onClick = onNavigateToCamera,
                modifier = Modifier
                    .fillMaxWidth()
                    .height(84.dp)
                    .semantics { contentDescription = "Start Camera for Scene Understanding and obstacle detection." },
                shape = RoundedCornerShape(16.dp),
                colors = ButtonDefaults.buttonColors(
                    containerColor = AccentPrimary,
                    contentColor = TextOnAccent
                )
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.Center
                ) {
                    Icon(
                        Icons.Default.CameraAlt,
                        contentDescription = null,
                        modifier = Modifier.size(34.dp)
                    )
                    Spacer(Modifier.width(14.dp))
                    Text(
                        "START CAMERA",
                        fontSize = 20.sp,
                        fontWeight = FontWeight.Bold
                    )
                }
            }

            // 3. Accessible Button 2: [ RECOGNIZE CURRENCY & COINS ]
            Button(
                onClick = onNavigateToCurrency,
                modifier = Modifier
                    .fillMaxWidth()
                    .height(84.dp)
                    .semantics { contentDescription = "Recognize Indian currency notes and coins in real-time." },
                shape = RoundedCornerShape(16.dp),
                colors = ButtonDefaults.buttonColors(
                    containerColor = Color(0xFFD4AF37), // Gold/Amber accent
                    contentColor = Color.Black
                )
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.Center
                ) {
                    Icon(
                        Icons.Default.Payments,
                        contentDescription = null,
                        modifier = Modifier.size(34.dp),
                        tint = Color.Black
                    )
                    Spacer(Modifier.width(14.dp))
                    Text(
                        "RECOGNIZE CURRENCY",
                        fontSize = 20.sp,
                        fontWeight = FontWeight.Bold,
                        color = Color.Black
                    )
                }
            }

            // 4. Accessible Button 3: [ READ TEXT & NUMBERS ]
            Button(
                onClick = onNavigateToTextReader,
                modifier = Modifier
                    .fillMaxWidth()
                    .height(84.dp)
                    .semantics { contentDescription = "Read printed text, labels, signs, prices, and numbers aloud." },
                shape = RoundedCornerShape(16.dp),
                colors = ButtonDefaults.buttonColors(
                    containerColor = Color(0xFF00B4D8), // Cyan/Teal accent
                    contentColor = Color.Black
                )
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.Center
                ) {
                    Icon(
                        Icons.Default.MenuBook,
                        contentDescription = null,
                        modifier = Modifier.size(34.dp),
                        tint = Color.Black
                    )
                    Spacer(Modifier.width(14.dp))
                    Text(
                        "READ TEXT & NUMBERS",
                        fontSize = 20.sp,
                        fontWeight = FontWeight.Bold,
                        color = Color.Black
                    )
                }
            }

            // 4. Accessible Button 3: [ NAVIGATE / SAFE PATH ]
            Button(
                onClick = {
                    showDestinationDialog = true
                },
                modifier = Modifier
                    .fillMaxWidth()
                    .height(84.dp)
                    .semantics { contentDescription = "Start Navigation and find safest accessible route." },
                shape = RoundedCornerShape(16.dp),
                colors = ButtonDefaults.buttonColors(
                    containerColor = AccentSecondary,
                    contentColor = TextOnAccent
                )
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.Center
                ) {
                    Icon(
                        Icons.Default.Navigation,
                        contentDescription = null,
                        modifier = Modifier.size(34.dp)
                    )
                    Spacer(Modifier.width(14.dp))
                    Text(
                        "NAVIGATE",
                        fontSize = 20.sp,
                        fontWeight = FontWeight.Bold
                    )
                }
            }

            // 5. Accessible Button 4: [ EMERGENCY SOS ]
            Button(
                onClick = onNavigateToEmergency,
                modifier = Modifier
                    .fillMaxWidth()
                    .height(90.dp)
                    .semantics { contentDescription = "Emergency SOS button. Activates emergency help workflow." },
                shape = RoundedCornerShape(16.dp),
                colors = ButtonDefaults.buttonColors(
                    containerColor = AccentEmergency,
                    contentColor = TextPrimary
                )
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.Center
                ) {
                    Icon(
                        Icons.Default.Warning,
                        contentDescription = null,
                        modifier = Modifier.size(40.dp)
                    )
                    Spacer(Modifier.width(16.dp))
                    Text(
                        "EMERGENCY SOS",
                        fontSize = 24.sp,
                        fontWeight = FontWeight.ExtraBold
                    )
                }
            }

            // 5. System Status Feed
            Card(
                modifier = Modifier.fillMaxWidth(),
                colors = CardDefaults.cardColors(containerColor = DarkSurface),
                shape = RoundedCornerShape(12.dp)
            ) {
                Column(modifier = Modifier.padding(16.dp)) {
                    Text(
                        "System Status",
                        style = MaterialTheme.typography.titleMedium,
                        color = AccentPrimary,
                        fontWeight = FontWeight.Bold
                    )
                    Spacer(Modifier.height(8.dp))
                    Text(
                        uiState.statusMessage,
                        style = MaterialTheme.typography.bodyLarge,
                        color = TextPrimary
                    )
                }
            }
        }
    }

    // User Profile / Account Configuration Modal
    if (uiState.showUserProfileDialog) {
        UserProfileDialog(
            currentProfile = uiState.userProfile,
            onDismiss = { viewModel.showUserProfileDialog(false) },
            onSave = { name, phone, email, notes ->
                viewModel.saveUserProfile(name, phone, email, notes)
            }
        )
    }

    // Language Selection Modal
    if (showLanguageDialog) {
        AlertDialog(
            onDismissRequest = { showLanguageDialog = false },
            title = { Text("Select Language / भाषा निवडा", color = TextPrimary) },
            text = {
                Column {
                    AppLanguage.values().forEach { lang ->
                        TextButton(
                            onClick = {
                                viewModel.setLanguage(lang)
                                showLanguageDialog = false
                            },
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Text(
                                "${lang.displayName} (${lang.code})",
                                fontSize = 20.sp,
                                color = if (uiState.language == lang) AccentPrimary else TextPrimary,
                                fontWeight = if (uiState.language == lang) FontWeight.Bold else FontWeight.Normal
                            )
                        }
                    }
                }
            },
            confirmButton = {
                TextButton(onClick = { showLanguageDialog = false }) {
                    Text("Close", color = AccentPrimary)
                }
            },
            containerColor = DarkSurface
        )
    }

    // Comprehensive Diagnostics & Developer Configuration Modal
    if (showDiagnosticsDialog) {
        DiagnosticsDialog(
            viewModel = viewModel,
            uiState = uiState,
            onDismiss = { showDiagnosticsDialog = false },
            onSaveUrl = { newUrl ->
                viewModel.setBackendUrl(newUrl)
                showDiagnosticsDialog = false
            }
        )
    }

    // Destination Input Dialog
    if (showDestinationDialog) {
        AlertDialog(
            onDismissRequest = { showDestinationDialog = false },
            title = { Text("Enter Destination", color = TextPrimary) },
            text = {
                OutlinedTextField(
                    value = textDestinationInput,
                    onValueChange = { textDestinationInput = it },
                    label = { Text("Destination (e.g. Nagpur Railway Station)") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                    colors = OutlinedTextFieldDefaults.colors(
                        focusedTextColor = TextPrimary,
                        unfocusedTextColor = TextPrimary,
                        focusedBorderColor = AccentPrimary,
                        unfocusedBorderColor = DarkSurfaceVariant
                    )
                )
            },
            confirmButton = {
                Button(
                    onClick = {
                        if (textDestinationInput.isNotBlank()) {
                            val dest = textDestinationInput.trim()
                            viewModel.startNavigationTo(dest)
                            showDestinationDialog = false
                            textDestinationInput = ""
                        }
                    },
                    colors = ButtonDefaults.buttonColors(containerColor = AccentPrimary)
                ) {
                    Text("Start", color = TextOnAccent)
                }
            },
            dismissButton = {
                TextButton(onClick = { showDestinationDialog = false }) {
                    Text("Cancel", color = TextSecondary)
                }
            },
            containerColor = DarkSurface
        )
    }
}

@Composable
fun DiagnosticsDialog(
    viewModel: MainViewModel,
    uiState: SafeVisionUiState,
    onDismiss: () -> Unit,
    onSaveUrl: (String) -> Unit
) {
    var urlInput by remember { mutableStateOf(uiState.backendBaseUrl) }
    val netState = uiState.networkState

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Developer Diagnostics & Network", color = TextPrimary, fontWeight = FontWeight.Bold) },
        text = {
            Column(
                modifier = Modifier.verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                // Section 1: Network Transport & Internet
                Text("Network State:", fontWeight = FontWeight.Bold, fontSize = 13.sp, color = AccentPrimary)
                DiagnosticRow("Transport", netState.transport.displayName, netState.transport != NetworkTransport.NONE)
                DiagnosticRow("Device Network", if (netState.isNetworkConnected) "CONNECTED" else "DISCONNECTED", netState.isNetworkConnected)
                DiagnosticRow("Internet", if (netState.isInternetValidated) "AVAILABLE" else "UNAVAILABLE", netState.isInternetValidated)

                HorizontalDivider(color = DarkSurfaceVariant, modifier = Modifier.padding(vertical = 2.dp))

                // Section 2: Backend Reachability & Health Check
                Text("Backend State:", fontWeight = FontWeight.Bold, fontSize = 13.sp, color = AccentPrimary)
                DiagnosticRow("Base URL", AppConfig.extractHost(netState.resolvedBaseUrl.ifBlank { uiState.backendBaseUrl }), true)
                DiagnosticRow("Backend", if (netState.isBackendReachable) "CONNECTED" else "UNREACHABLE", netState.isBackendReachable)
                DiagnosticRow("Last HTTP Status", if (netState.lastHttpStatus > 0) "${netState.lastHttpStatus} OK" else "N/A", netState.lastHttpStatus == 200)
                if (!netState.errorMessage.isNullOrBlank()) {
                    DiagnosticRow("Last Error", netState.errorMessage, false)
                }

                HorizontalDivider(color = DarkSurfaceVariant, modifier = Modifier.padding(vertical = 2.dp))

                // Section 3: GPS Positioning (Independent)
                val gpsReady = uiState.location.gpsReadiness == GpsReadinessState.GPS_READY
                Text("GPS State:", fontWeight = FontWeight.Bold, fontSize = 13.sp, color = AccentPrimary)
                DiagnosticRow("GPS Readiness", uiState.location.gpsReadiness.name, gpsReady)
                DiagnosticRow("Location Source", uiState.location.providerType.name, uiState.location.providerType == LocationProviderType.REAL_GPS)
                DiagnosticRow("GPS Accuracy", "±${uiState.location.accuracy.toInt()}m (${uiState.location.gpsQuality.name})", gpsReady)
                if (uiState.location.latitude != 0.0) {
                    DiagnosticRow("Coordinates", "${String.format("%.4f", uiState.location.latitude)}, ${String.format("%.4f", uiState.location.longitude)}", true)
                }

                HorizontalDivider(color = DarkSurfaceVariant, modifier = Modifier.padding(vertical = 2.dp))

                // Section 4: Navigation State
                val navActive = uiState.navigationState == NavigationState.NAVIGATING
                val route = uiState.selectedRoute
                Text("Navigation State:", fontWeight = FontWeight.Bold, fontSize = 13.sp, color = AccentPrimary)
                DiagnosticRow("Navigation State", uiState.navigationState.name, navActive)
                DiagnosticRow("Route Loaded", if (route != null) "${route.summary} (${route.distanceText}, ${route.steps.size} steps)" else "NONE", route != null)
                if (uiState.activeGuidance != null) {
                    DiagnosticRow("Remaining Distance", "${uiState.activeGuidance.remainingDistanceMeters.toInt()}m", true)
                }
                DiagnosticRow("Local Autonomous Engine", if (uiState.isOfflineNavigationFallback) "ACTIVE (OFFLINE RESILIENT)" else "ONLINE SYNC", true)

                HorizontalDivider(color = DarkSurfaceVariant, modifier = Modifier.padding(vertical = 4.dp))

                Text(
                    "Configured Backend URL:",
                    fontWeight = FontWeight.Bold,
                    fontSize = 13.sp,
                    color = TextPrimary
                )

                // Quick Presets
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(6.dp)
                ) {
                    OutlinedButton(
                        onClick = { urlInput = "http://10.114.112.181:8000/api/v1/" },
                        modifier = Modifier.weight(1f),
                        contentPadding = PaddingValues(2.dp)
                    ) {
                        Text("PC LAN", fontSize = 11.sp, maxLines = 1)
                    }
                    OutlinedButton(
                        onClick = { urlInput = AppConfig.DEFAULT_EMULATOR_URL },
                        modifier = Modifier.weight(1f),
                        contentPadding = PaddingValues(2.dp)
                    ) {
                        Text("Emulator", fontSize = 11.sp, maxLines = 1)
                    }
                    OutlinedButton(
                        onClick = { urlInput = AppConfig.DEFAULT_PRODUCTION_URL },
                        modifier = Modifier.weight(1f),
                        contentPadding = PaddingValues(2.dp)
                    ) {
                        Text("Cloud", fontSize = 11.sp, maxLines = 1)
                    }
                }

                OutlinedTextField(
                    value = urlInput,
                    onValueChange = { urlInput = it },
                    label = { Text("API Base URL") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                    colors = OutlinedTextFieldDefaults.colors(
                        focusedTextColor = TextPrimary,
                        unfocusedTextColor = TextPrimary,
                        focusedBorderColor = AccentPrimary,
                        unfocusedBorderColor = DarkSurfaceVariant
                    )
                )
            }
        },
        confirmButton = {
            Button(
                onClick = { onSaveUrl(urlInput.trim()) },
                colors = ButtonDefaults.buttonColors(containerColor = AccentPrimary)
            ) {
                Text("Save & Reconnect", color = TextOnAccent)
            }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) {
                Text("Close", color = TextSecondary)
            }
        },
        containerColor = DarkSurface
    )
}

@Composable
fun DiagnosticRow(label: String, value: String, isOk: Boolean) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.SpaceBetween,
        verticalAlignment = Alignment.CenterVertically
    ) {
        Text(label, fontSize = 12.sp, color = TextPrimary)
        Surface(
            color = (if (isOk) AccentSuccess else AccentEmergency).copy(alpha = 0.2f),
            shape = RoundedCornerShape(6.dp)
        ) {
            Text(
                value,
                color = if (isOk) AccentSuccess else AccentEmergency,
                fontWeight = FontWeight.Bold,
                fontSize = 11.sp,
                modifier = Modifier.padding(horizontal = 6.dp, vertical = 2.dp)
            )
        }
    }
}

@Composable
fun StatusCard(
    uiState: SafeVisionUiState,
    onRetryBackend: () -> Unit,
    onOpenDiagnostics: () -> Unit
) {
    Card(
        modifier = Modifier.fillMaxWidth(),
        colors = CardDefaults.cardColors(containerColor = DarkSurface),
        shape = RoundedCornerShape(12.dp)
    ) {
        Column(modifier = Modifier.padding(16.dp)) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                // GPS Quality Badge (Completely Independent from Network)
                val badgeColor = when {
                    uiState.location.gpsQuality == GpsQuality.LOCATION_PERMISSION_REQUIRED -> AccentEmergency
                    uiState.location.gpsQuality == GpsQuality.GPS_DISABLED -> AccentEmergency
                    !uiState.location.isValidCoordinates() -> Color.Gray
                    uiState.location.accuracy <= 25.0f -> AccentSuccess
                    uiState.location.accuracy <= 50.0f -> AccentSuccess
                    uiState.location.accuracy <= 100.0f -> AccentSecondary
                    else -> AccentWarning
                }
                val providerLabel = uiState.location.getStatusBadgeText()

                Surface(
                    color = badgeColor.copy(alpha = 0.2f),
                    shape = RoundedCornerShape(8.dp)
                ) {
                    Text(
                        providerLabel,
                        color = badgeColor,
                        fontWeight = FontWeight.Bold,
                        fontSize = 12.sp,
                        modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp)
                    )
                }

                // Active Language
                Text(
                    uiState.language.displayName,
                    color = AccentPrimary,
                    fontWeight = FontWeight.Bold,
                    fontSize = 15.sp
                )
            }

            Spacer(Modifier.height(8.dp))

            // Reactive Network & Backend Connectivity Row
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                val netState = uiState.networkState
                val (backendLabel, backendColor) = when {
                    !netState.isNetworkConnected -> "NO NETWORK" to Color.Gray
                    netState.isBackendReachable -> "BACKEND CONNECTED" to AccentSuccess
                    netState.status == NetworkStatus.CONNECTING -> {
                        val attempt = if (netState.retryAttempt > 0) " (${netState.retryAttempt}/3)" else ""
                        "CONNECTING$attempt..." to AccentPrimary
                    }
                    netState.status == NetworkStatus.WIFI_AVAILABLE_NO_INTERNET -> "WIFI (NO INTERNET)" to AccentEmergency
                    netState.status == NetworkStatus.SERVER_TIMEOUT -> "SERVER TIMEOUT" to AccentEmergency
                    netState.status == NetworkStatus.HTTP_ERROR -> "SERVER HTTP ERROR" to AccentEmergency
                    else -> "BACKEND UNAVAILABLE" to AccentEmergency
                }

                Surface(
                    color = backendColor.copy(alpha = 0.15f),
                    shape = RoundedCornerShape(8.dp)
                ) {
                    Text(
                        backendLabel,
                        color = backendColor,
                        fontWeight = FontWeight.Bold,
                        fontSize = 11.sp,
                        modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp)
                    )
                }

                Row {
                    if (!netState.isOperational) {
                        TextButton(
                            onClick = onRetryBackend,
                            contentPadding = PaddingValues(horizontal = 6.dp, vertical = 2.dp),
                            modifier = Modifier.semantics { contentDescription = "Reconnect to backend server" }
                        ) {
                            Text("Reconnect", color = AccentPrimary, fontSize = 12.sp, fontWeight = FontWeight.Bold)
                        }
                    }
                    TextButton(
                        onClick = onOpenDiagnostics,
                        contentPadding = PaddingValues(horizontal = 6.dp, vertical = 2.dp)
                    ) {
                        Text("Diagnostics", color = TextSecondary, fontSize = 12.sp)
                    }
                }
            }

            Spacer(Modifier.height(4.dp))

            // Location address or coordinates
            if (uiState.location.latitude != 0.0) {
                val locationText = if (!uiState.location.address.isNullOrBlank()) {
                    uiState.location.address
                } else {
                    "${String.format("%.4f", uiState.location.latitude)}, ${String.format("%.4f", uiState.location.longitude)}"
                }
                Text(
                    locationText,
                    fontSize = 13.sp,
                    color = TextSecondary
                )
            }
        }
    }
}

@Composable
fun UserProfileDialog(
    currentProfile: com.safevision.ai.data.model.UserProfile,
    onDismiss: () -> Unit,
    onSave: (fullName: String, phone: String?, email: String?, notes: String?) -> Unit
) {
    var fullName by remember { mutableStateOf(currentProfile.fullName) }
    var phone by remember { mutableStateOf(currentProfile.phoneNumber ?: "") }
    var email by remember { mutableStateOf(currentProfile.email ?: "") }
    var notes by remember { mutableStateOf(currentProfile.emergencyNotes ?: "") }
    var errorMessage by remember { mutableStateOf<String?>(null) }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Icon(
                    Icons.Default.AccountCircle,
                    contentDescription = null,
                    tint = AccentPrimary,
                    modifier = Modifier.size(28.dp)
                )
                Spacer(Modifier.width(8.dp))
                Text(
                    "User Account & Profile",
                    color = TextPrimary,
                    fontWeight = FontWeight.Bold,
                    fontSize = 18.sp
                )
            }
        },
        text = {
            Column(
                modifier = Modifier.verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Text(
                    "Your name will be included in the emergency SMS dispatched to your contacts.",
                    fontSize = 13.sp,
                    color = TextSecondary
                )

                OutlinedTextField(
                    value = fullName,
                    onValueChange = {
                        fullName = it
                        if (it.isNotBlank()) errorMessage = null
                    },
                    label = { Text("Your Full Name (Required)") },
                    placeholder = { Text("e.g. Kajal Giradkar") },
                    singleLine = true,
                    isError = errorMessage != null,
                    modifier = Modifier.fillMaxWidth()
                )

                if (errorMessage != null) {
                    Text(errorMessage!!, color = AccentEmergency, fontSize = 12.sp)
                }

                OutlinedTextField(
                    value = phone,
                    onValueChange = { phone = it },
                    label = { Text("Your Phone Number (Optional)") },
                    placeholder = { Text("e.g. +91 98765 43210") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth()
                )

                OutlinedTextField(
                    value = email,
                    onValueChange = { email = it },
                    label = { Text("Your Email Address (Optional)") },
                    placeholder = { Text("e.g. kajal@example.com") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth()
                )

                OutlinedTextField(
                    value = notes,
                    onValueChange = { notes = it },
                    label = { Text("Emergency / Medical Notes (Optional)") },
                    placeholder = { Text("e.g. Visually impaired user") },
                    modifier = Modifier.fillMaxWidth()
                )
            }
        },
        confirmButton = {
            Button(
                onClick = {
                    if (fullName.isBlank()) {
                        errorMessage = "Please enter your name."
                    } else {
                        onSave(fullName, phone, email, notes)
                    }
                },
                colors = ButtonDefaults.buttonColors(containerColor = AccentPrimary)
            ) {
                Text("Save Profile", fontWeight = FontWeight.Bold)
            }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) {
                Text("Cancel", color = TextSecondary)
            }
        },
        containerColor = DarkSurface
    )
}



