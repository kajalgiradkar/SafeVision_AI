package com.safevision.ai.ui.screens

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.provider.ContactsContract
import android.util.Log
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.automirrored.filled.Send
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.content.ContextCompat
import com.safevision.ai.data.model.EmergencyContact
import com.safevision.ai.data.model.EmergencyStatus
import com.safevision.ai.data.model.GpsQuality
import com.safevision.ai.data.model.LocationProviderType
import com.safevision.ai.ui.theme.*
import com.safevision.ai.ui.viewmodel.MainViewModel
import com.safevision.ai.ui.viewmodel.SafeVisionUiState

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun EmergencyScreen(
    viewModel: MainViewModel,
    uiState: SafeVisionUiState,
    onBack: () -> Unit
) {
    val context = LocalContext.current
    val keyboardController = LocalSoftwareKeyboardController.current
    val scrollState = rememberScrollState()

    val isActivated = uiState.emergencyStatus == EmergencyStatus.ACTIVATED
    val isDispatching = uiState.isEmergencyDispatching
    val selectedContact = uiState.emergencyContact

    var manualNumberInput by remember { mutableStateOf("") }
    var manualNameInput by remember { mutableStateOf("") }
    var permissionDeniedExplanation by remember { mutableStateOf(false) }

    // Runtime Permission Launcher for SEND_SMS
    val sendSmsPermissionLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.RequestPermission()
    ) { isGranted ->
        Log.i("SafeVision_Emergency", "SEND_SMS permission result: $isGranted")
    }

    // Native ContactsContract Picker
    val contactPickerLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.StartActivityForResult()
    ) { result ->
        if (result.resultCode == Activity.RESULT_OK) {
            val contactUri: Uri? = result.data?.data
            if (contactUri != null) {
                try {
                    val projection = arrayOf(
                        ContactsContract.CommonDataKinds.Phone.DISPLAY_NAME,
                        ContactsContract.CommonDataKinds.Phone.NUMBER
                    )
                    context.contentResolver.query(contactUri, projection, null, null, null)?.use { cursor ->
                        if (cursor.moveToFirst()) {
                            val nameIndex = cursor.getColumnIndex(ContactsContract.CommonDataKinds.Phone.DISPLAY_NAME)
                            val numberIndex = cursor.getColumnIndex(ContactsContract.CommonDataKinds.Phone.NUMBER)

                            val name = if (nameIndex >= 0) cursor.getString(nameIndex) else "Selected Contact"
                            val rawNumber = if (numberIndex >= 0) cursor.getString(numberIndex) else ""

                            val normalized = rawNumber.replace(Regex("[\\s\\-\\(\\)\\.]"), "").trim()
                            if (normalized.isNotBlank()) {
                                viewModel.setEmergencyContact(
                                    EmergencyContact(
                                        name = if (!name.isNullOrBlank()) name else "Selected Contact",
                                        phoneNumber = normalized
                                    )
                                )
                                permissionDeniedExplanation = false
                            } else {
                                viewModel.toggleManualPhoneInput(true)
                            }
                        }
                    }
                } catch (e: Exception) {
                    Log.e("SafeVision_Emergency", "Error extracting picked contact: ${e.message}", e)
                    viewModel.toggleManualPhoneInput(true)
                }
            }
        }
    }

    // Runtime Permission Launcher for READ_CONTACTS
    val permissionLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.RequestPermission()
    ) { isGranted ->
        viewModel.setContactsPermissionGranted(isGranted)
        if (isGranted) {
            permissionDeniedExplanation = false
            val pickIntent = Intent(Intent.ACTION_PICK, ContactsContract.CommonDataKinds.Phone.CONTENT_URI)
            try {
                contactPickerLauncher.launch(pickIntent)
            } catch (e: Exception) {
                Log.e("SafeVision_Emergency", "Failed to launch contact picker intent: ${e.message}")
                viewModel.toggleManualPhoneInput(true)
            }
        } else {
            permissionDeniedExplanation = true
        }
    }

    fun requestContactSelection() {
        val permissionCheck = ContextCompat.checkSelfPermission(context, Manifest.permission.READ_CONTACTS)
        if (permissionCheck == PackageManager.PERMISSION_GRANTED) {
            permissionDeniedExplanation = false
            val pickIntent = Intent(Intent.ACTION_PICK, ContactsContract.CommonDataKinds.Phone.CONTENT_URI)
            try {
                contactPickerLauncher.launch(pickIntent)
            } catch (e: Exception) {
                Log.e("SafeVision_Emergency", "Failed to launch contact picker intent: ${e.message}")
                viewModel.toggleManualPhoneInput(true)
            }
        } else {
            permissionLauncher.launch(Manifest.permission.READ_CONTACTS)
        }
    }

    // Auto-check SMS permission on enter
    LaunchedEffect(Unit) {
        if (ContextCompat.checkSelfPermission(context, Manifest.permission.SEND_SMS) != PackageManager.PERMISSION_GRANTED) {
            sendSmsPermissionLauncher.launch(Manifest.permission.SEND_SMS)
        }
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Emergency SOS", fontWeight = FontWeight.Bold) },
                navigationIcon = {
                    IconButton(
                        onClick = onBack,
                        modifier = Modifier.semantics { contentDescription = "Back to Main Menu" }
                    ) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = null, tint = TextPrimary)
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
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .padding(horizontal = 20.dp, vertical = 12.dp)
                .verticalScroll(scrollState),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            // ─── 1. Warning / Status Banner ──────────────────────────────────
            Card(
                modifier = Modifier.fillMaxWidth(),
                colors = CardDefaults.cardColors(
                    containerColor = when {
                        isActivated -> AccentSuccess.copy(alpha = 0.2f)
                        isDispatching -> AccentPrimary.copy(alpha = 0.2f)
                        else -> AccentEmergency.copy(alpha = 0.2f)
                    }
                ),
                shape = RoundedCornerShape(16.dp)
            ) {
                Column(
                    modifier = Modifier.padding(18.dp),
                    horizontalAlignment = Alignment.CenterHorizontally
                ) {
                    Icon(
                        when {
                            isActivated -> Icons.Default.CheckCircle
                            isDispatching -> Icons.Default.HourglassTop
                            else -> Icons.Default.Warning
                        },
                        contentDescription = null,
                        tint = when {
                            isActivated -> AccentSuccess
                            isDispatching -> AccentPrimary
                            else -> AccentEmergency
                        },
                        modifier = Modifier.size(52.dp)
                    )
                    Spacer(Modifier.height(10.dp))
                    Text(
                        when {
                            isActivated -> "EMERGENCY ALERT DISPATCHED"
                            isDispatching -> "DISPATCHING SOS ALERT..."
                            else -> "CONFIRMATION REQUIRED"
                        },
                        fontSize = 20.sp,
                        fontWeight = FontWeight.ExtraBold,
                        color = when {
                            isActivated -> AccentSuccess
                            isDispatching -> AccentPrimary
                            else -> AccentEmergency
                        },
                        textAlign = TextAlign.Center
                    )
                    Spacer(Modifier.height(8.dp))
                    Text(
                        when {
                            isActivated -> "Your emergency location has been sent to ${selectedContact?.name ?: "your emergency contact"}."
                            isDispatching -> "Transmitting live GPS telemetry and alert payload to emergency backend..."
                            selectedContact == null -> "Please select or enter an emergency contact below before confirming the SOS alert."
                            else -> "Emergency alert ready for ${selectedContact.name}. Tap CONFIRM SOS or say 'Confirm' to dispatch."
                        },
                        fontSize = 15.sp,
                        color = TextPrimary,
                        textAlign = TextAlign.Center
                    )
                }
            }

            // ─── 1.5 Sender User Account Card ─────────────────────────────────
            Card(
                modifier = Modifier.fillMaxWidth(),
                colors = CardDefaults.cardColors(containerColor = DarkSurface),
                shape = RoundedCornerShape(14.dp)
            ) {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(14.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.SpaceBetween
                ) {
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        modifier = Modifier.weight(1f)
                    ) {
                        Icon(
                            Icons.Default.AccountCircle,
                            contentDescription = null,
                            tint = AccentPrimary,
                            modifier = Modifier.size(32.dp)
                        )
                        Spacer(Modifier.width(10.dp))
                        Column {
                            Text(
                                "Sender Name (Included in SOS SMS)",
                                fontSize = 12.sp,
                                color = TextSecondary
                            )
                            Text(
                                if (uiState.userProfile.fullName.isNotBlank()) uiState.userProfile.fullName else "SafeVision User (Tap to set)",
                                fontSize = 16.sp,
                                fontWeight = FontWeight.Bold,
                                color = if (uiState.userProfile.fullName.isNotBlank()) TextPrimary else AccentWarning
                            )
                        }
                    }
                    OutlinedButton(
                        onClick = { viewModel.showUserProfileDialog(true) },
                        shape = RoundedCornerShape(8.dp),
                        modifier = Modifier.semantics { contentDescription = "Edit user name for emergency alert" }
                    ) {
                        Text(if (uiState.userProfile.fullName.isNotBlank()) "Edit" else "Set Name", fontSize = 12.sp)
                    }
                }
            }

            // ─── 1.6 SMS Dispatch Status Card (if dispatched) ───────────────────
            if (uiState.smsDispatchResult != null) {
                val res = uiState.smsDispatchResult
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    colors = CardDefaults.cardColors(
                        containerColor = if (res.isSuccess) AccentSuccess.copy(alpha = 0.15f) else AccentWarning.copy(alpha = 0.15f)
                    ),
                    shape = RoundedCornerShape(14.dp)
                ) {
                    Column(modifier = Modifier.padding(14.dp)) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Icon(
                                if (res.isSuccess) Icons.Default.CheckCircle else Icons.Default.Sms,
                                contentDescription = null,
                                tint = if (res.isSuccess) AccentSuccess else AccentWarning,
                                modifier = Modifier.size(24.dp)
                            )
                            Spacer(Modifier.width(8.dp))
                            Text(
                                if (res.isSuccess) "Direct SIM SMS Dispatched!" else "SMS Delivery Note",
                                fontWeight = FontWeight.Bold,
                                color = if (res.isSuccess) AccentSuccess else AccentWarning,
                                fontSize = 15.sp
                            )
                        }
                        Spacer(Modifier.height(6.dp))
                        Text(
                            res.message,
                            fontSize = 13.sp,
                            color = TextPrimary
                        )
                        if (res.method == com.safevision.ai.domain.emergency.SmsDeliveryMethod.NATIVE_APP_INTENT && selectedContact != null) {
                            Spacer(Modifier.height(8.dp))
                            Button(
                                onClick = {
                                    val intent = com.safevision.ai.domain.emergency.SmsDispatcher.createSmsAppIntent(
                                        selectedContact.phoneNumber,
                                        res.formattedMessage
                                    )
                                    context.startActivity(intent)
                                },
                                colors = ButtonDefaults.buttonColors(containerColor = AccentPrimary),
                                shape = RoundedCornerShape(8.dp),
                                modifier = Modifier.fillMaxWidth()
                            ) {
                                Icon(Icons.Default.Sms, contentDescription = null, modifier = Modifier.size(18.dp))
                                Spacer(Modifier.width(8.dp))
                                Text("Open SMS App to Send", fontSize = 14.sp, fontWeight = FontWeight.Bold)
                            }
                        }
                    }
                }
            }

            // ─── 2. Emergency Contact Selection Section ───────────────────────
            Card(
                modifier = Modifier.fillMaxWidth(),
                colors = CardDefaults.cardColors(containerColor = DarkSurface),
                shape = RoundedCornerShape(14.dp)
            ) {
                Column(modifier = Modifier.padding(16.dp)) {
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Icon(
                            Icons.Default.ContactPhone,
                            contentDescription = null,
                            tint = AccentPrimary,
                            modifier = Modifier.size(24.dp)
                        )
                        Spacer(Modifier.width(10.dp))
                        Text(
                            "Emergency Contact",
                            style = MaterialTheme.typography.titleMedium,
                            color = AccentPrimary,
                            fontWeight = FontWeight.Bold
                        )
                    }

                    Spacer(Modifier.height(12.dp))

                    if (selectedContact != null) {
                        // Contact is Selected
                        Card(
                            modifier = Modifier
                                .fillMaxWidth()
                                .semantics {
                                    contentDescription = "Selected emergency contact: ${selectedContact.name}, phone number: ${selectedContact.accessibleSpokenNumber}"
                                },
                            colors = CardDefaults.cardColors(containerColor = DarkSurfaceVariant),
                            shape = RoundedCornerShape(10.dp)
                        ) {
                            Row(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .padding(14.dp),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.SpaceBetween
                            ) {
                                Row(
                                    verticalAlignment = Alignment.CenterVertically,
                                    modifier = Modifier.weight(1f)
                                ) {
                                    Icon(
                                        Icons.Default.Person,
                                        contentDescription = null,
                                        tint = AccentSuccess,
                                        modifier = Modifier.size(36.dp)
                                    )
                                    Spacer(Modifier.width(12.dp))
                                    Column {
                                        Text(
                                            selectedContact.name,
                                            fontSize = 18.sp,
                                            fontWeight = FontWeight.Bold,
                                            color = TextPrimary
                                        )
                                        Spacer(Modifier.height(2.dp))
                                        Text(
                                            selectedContact.phoneNumber,
                                            fontSize = 15.sp,
                                            color = TextSecondary,
                                            fontWeight = FontWeight.Medium
                                        )
                                    }
                                }

                                if (!isActivated && !isDispatching) {
                                    IconButton(
                                        onClick = { viewModel.clearEmergencyContact() },
                                        modifier = Modifier.semantics { contentDescription = "Remove emergency contact" }
                                    ) {
                                        Icon(Icons.Default.Close, contentDescription = null, tint = TextSecondary)
                                    }
                                }
                            }
                        }

                        if (!isActivated && !isDispatching) {
                            Spacer(Modifier.height(10.dp))
                            OutlinedButton(
                                onClick = { requestContactSelection() },
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .height(48.dp)
                                    .semantics { contentDescription = "Change emergency contact" },
                                shape = RoundedCornerShape(10.dp),
                                colors = ButtonDefaults.outlinedButtonColors(contentColor = AccentPrimary)
                            ) {
                                Icon(Icons.Default.Edit, contentDescription = null, modifier = Modifier.size(18.dp))
                                Spacer(Modifier.width(8.dp))
                                Text("Change Contact", fontWeight = FontWeight.SemiBold)
                            }
                        }
                    } else if (uiState.showManualPhoneInput) {
                        // Manual Phone Number Input Fallback
                        Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            OutlinedTextField(
                                value = manualNameInput,
                                onValueChange = { manualNameInput = it },
                                label = { Text("Contact Name (Optional)") },
                                placeholder = { Text("e.g. John Doe / Family") },
                                singleLine = true,
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .semantics { contentDescription = "Enter emergency contact name" },
                                colors = OutlinedTextFieldDefaults.colors(
                                    focusedBorderColor = AccentPrimary,
                                    unfocusedBorderColor = TextSecondary,
                                    focusedTextColor = TextPrimary,
                                    unfocusedTextColor = TextPrimary
                                )
                            )

                            OutlinedTextField(
                                value = manualNumberInput,
                                onValueChange = { manualNumberInput = it },
                                label = { Text("Emergency Phone Number *") },
                                placeholder = { Text("e.g. +91 98765 43210") },
                                singleLine = true,
                                keyboardOptions = KeyboardOptions(
                                    keyboardType = KeyboardType.Phone,
                                    imeAction = ImeAction.Done
                                ),
                                keyboardActions = KeyboardActions(
                                    onDone = {
                                        keyboardController?.hide()
                                        val clean = manualNumberInput.replace(Regex("[\\s\\-\\(\\)\\.]"), "").trim()
                                        if (clean.isNotBlank()) {
                                            viewModel.setEmergencyContact(
                                                EmergencyContact(
                                                    name = if (manualNameInput.isNotBlank()) manualNameInput.trim() else "Emergency Contact",
                                                    phoneNumber = clean
                                                )
                                            )
                                        }
                                    }
                                ),
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .semantics { contentDescription = "Enter emergency phone number" },
                                colors = OutlinedTextFieldDefaults.colors(
                                    focusedBorderColor = AccentPrimary,
                                    unfocusedBorderColor = TextSecondary,
                                    focusedTextColor = TextPrimary,
                                    unfocusedTextColor = TextPrimary
                                )
                            )

                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.spacedBy(8.dp)
                            ) {
                                Button(
                                    onClick = {
                                        keyboardController?.hide()
                                        val clean = manualNumberInput.replace(Regex("[\\s\\-\\(\\)\\.]"), "").trim()
                                        if (clean.isNotBlank()) {
                                            viewModel.setEmergencyContact(
                                                EmergencyContact(
                                                    name = if (manualNameInput.isNotBlank()) manualNameInput.trim() else "Emergency Contact",
                                                    phoneNumber = clean
                                                )
                                            )
                                        }
                                    },
                                    enabled = manualNumberInput.isNotBlank(),
                                    modifier = Modifier
                                        .weight(1f)
                                        .height(48.dp)
                                        .semantics { contentDescription = "Save entered emergency contact" },
                                    colors = ButtonDefaults.buttonColors(containerColor = AccentPrimary),
                                    shape = RoundedCornerShape(10.dp)
                                ) {
                                    Text("Save Contact", fontWeight = FontWeight.Bold)
                                }

                                OutlinedButton(
                                    onClick = { requestContactSelection() },
                                    modifier = Modifier
                                        .weight(1f)
                                        .height(48.dp)
                                        .semantics { contentDescription = "Choose from device contacts instead" },
                                    shape = RoundedCornerShape(10.dp)
                                ) {
                                    Text("Pick Contact", fontSize = 13.sp)
                                }
                            }
                        }
                    } else {
                        // No contact selected yet
                        Column(
                            modifier = Modifier.fillMaxWidth(),
                            verticalArrangement = Arrangement.spacedBy(10.dp)
                        ) {
                            Button(
                                onClick = { requestContactSelection() },
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .height(56.dp)
                                    .semantics { contentDescription = "Select emergency contact from device contacts" },
                                shape = RoundedCornerShape(12.dp),
                                colors = ButtonDefaults.buttonColors(containerColor = AccentPrimary)
                            ) {
                                Row(verticalAlignment = Alignment.CenterVertically) {
                                    Icon(Icons.Default.PersonAdd, contentDescription = null, modifier = Modifier.size(24.dp))
                                    Spacer(Modifier.width(10.dp))
                                    Text("Select Emergency Contact", fontSize = 16.sp, fontWeight = FontWeight.Bold)
                                }
                            }

                            TextButton(
                                onClick = { viewModel.toggleManualPhoneInput(true) },
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .semantics { contentDescription = "Enter emergency phone number manually" }
                            ) {
                                Text(
                                    "Or enter phone number manually",
                                    color = TextSecondary,
                                    fontSize = 14.sp
                                )
                            }

                            if (permissionDeniedExplanation) {
                                Card(
                                    colors = CardDefaults.cardColors(containerColor = DarkSurfaceVariant),
                                    shape = RoundedCornerShape(8.dp),
                                    modifier = Modifier.fillMaxWidth()
                                ) {
                                    Column(modifier = Modifier.padding(12.dp)) {
                                        Text(
                                            "Contacts access permission is required to choose a contact from your address book.",
                                            fontSize = 13.sp,
                                            color = TextPrimary
                                        )
                                        Spacer(Modifier.height(8.dp))
                                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                            Button(
                                                onClick = { permissionLauncher.launch(Manifest.permission.READ_CONTACTS) },
                                                colors = ButtonDefaults.buttonColors(containerColor = AccentPrimary),
                                                shape = RoundedCornerShape(6.dp),
                                                modifier = Modifier.semantics { contentDescription = "Grant contacts permission" }
                                            ) {
                                                Text("Grant Permission", fontSize = 12.sp)
                                            }
                                            OutlinedButton(
                                                onClick = { viewModel.toggleManualPhoneInput(true) },
                                                shape = RoundedCornerShape(6.dp),
                                                modifier = Modifier.semantics { contentDescription = "Enter number manually" }
                                            ) {
                                                Text("Enter Manually", fontSize = 12.sp)
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }

            // ─── 3. Live Location Telemetry Display ───────────────────────────
            Card(
                modifier = Modifier.fillMaxWidth(),
                colors = CardDefaults.cardColors(containerColor = DarkSurface),
                shape = RoundedCornerShape(14.dp)
            ) {
                Column(modifier = Modifier.padding(16.dp)) {
                    Text(
                        "Live Location Telemetry",
                        style = MaterialTheme.typography.titleMedium,
                        color = AccentPrimary,
                        fontWeight = FontWeight.Bold
                    )
                    Spacer(Modifier.height(8.dp))

                    val loc = uiState.location
                    val addressText = loc.address ?: if (loc.isValidCoordinates()) "Address loading..." else "Locating current street address..."
                    val providerText = loc.getStatusBadgeText()
                    val providerColor = when {
                        loc.providerType == LocationProviderType.PERMISSION_DENIED || loc.gpsQuality == GpsQuality.LOCATION_PERMISSION_REQUIRED ->
                            AccentEmergency
                        loc.gpsQuality == GpsQuality.GPS_DISABLED ->
                            AccentEmergency
                        !loc.isValidCoordinates() ->
                            Color.Gray
                        loc.accuracy <= 50.0f ->
                            AccentSuccess
                        loc.accuracy <= 100.0f ->
                            AccentSecondary
                        else ->
                            AccentWarning
                    }

                    Text(
                        "Address: $addressText",
                        fontSize = 15.sp,
                        fontWeight = FontWeight.SemiBold,
                        color = TextPrimary
                    )
                    Spacer(Modifier.height(4.dp))
                    Text(
                        "Coordinates: ${if (loc.latitude != 0.0) String.format("%.5f", loc.latitude) else "--"}, ${if (loc.longitude != 0.0) String.format("%.5f", loc.longitude) else "--"}",
                        fontSize = 14.sp,
                        color = TextSecondary
                    )
                    Spacer(Modifier.height(4.dp))
                    Text(
                        "Accuracy: ${if (loc.isValidCoordinates()) "±${loc.accuracy.toInt()} meters" else "Searching..."}",
                        fontSize = 14.sp,
                        color = TextSecondary
                    )
                    Spacer(Modifier.height(4.dp))
                    Text(
                        "Status: $providerText",
                        fontSize = 14.sp,
                        color = providerColor,
                        fontWeight = FontWeight.Bold
                    )
                }
            }

            // ─── 4. Action Confirmation Buttons ───────────────────────────────
            Column(
                modifier = Modifier.fillMaxWidth(),
                verticalArrangement = Arrangement.spacedBy(14.dp)
            ) {
                if (!isActivated) {
                    val canConfirm = selectedContact != null && !isDispatching

                    Button(
                        onClick = { viewModel.confirmEmergency() },
                        enabled = canConfirm,
                        modifier = Modifier
                            .fillMaxWidth()
                            .height(76.dp)
                            .semantics {
                                contentDescription = if (selectedContact != null) {
                                    "Confirm Emergency SOS and dispatch alert with current GPS location to ${selectedContact.name}"
                                } else {
                                    "Confirm Emergency SOS is disabled. Please select an emergency contact first."
                                }
                            },
                        shape = RoundedCornerShape(16.dp),
                        colors = ButtonDefaults.buttonColors(
                            containerColor = AccentEmergency,
                            disabledContainerColor = DarkSurfaceVariant,
                            contentColor = TextPrimary,
                            disabledContentColor = TextSecondary
                        )
                    ) {
                        if (isDispatching) {
                            CircularProgressIndicator(
                                color = TextPrimary,
                                modifier = Modifier.size(28.dp),
                                strokeWidth = 3.dp
                            )
                            Spacer(Modifier.width(12.dp))
                            Text(
                                "DISPATCHING SOS...",
                                fontSize = 20.sp,
                                fontWeight = FontWeight.ExtraBold,
                                color = TextPrimary
                            )
                        } else {
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                Icon(
                                    Icons.AutoMirrored.Filled.Send,
                                    contentDescription = null,
                                    tint = if (canConfirm) TextPrimary else TextSecondary,
                                    modifier = Modifier.size(28.dp)
                                )
                                Spacer(Modifier.width(12.dp))
                                Text(
                                    if (selectedContact != null) "CONFIRM SOS" else "SELECT CONTACT FIRST",
                                    fontSize = 20.sp,
                                    fontWeight = FontWeight.ExtraBold,
                                    color = if (canConfirm) TextPrimary else TextSecondary
                                )
                            }
                        }
                    }
                }

                Button(
                    onClick = {
                        viewModel.cancelEmergency()
                        onBack()
                    },
                    enabled = !isDispatching,
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(64.dp)
                        .semantics {
                            contentDescription = if (isActivated) "Dismiss Emergency Screen" else "Cancel Emergency SOS"
                        },
                    shape = RoundedCornerShape(16.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = DarkSurfaceVariant)
                ) {
                    Text(
                        if (isActivated) "DISMISS / RETURN TO MAIN" else "CANCEL",
                        fontSize = 18.sp,
                        fontWeight = FontWeight.Bold,
                        color = TextPrimary
                    )
                }
            }
        }
    }
}

