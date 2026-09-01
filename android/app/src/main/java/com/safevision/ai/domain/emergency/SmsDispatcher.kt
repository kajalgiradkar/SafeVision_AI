package com.safevision.ai.domain.emergency

import android.Manifest
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.telephony.SmsManager
import android.util.Log
import androidx.core.content.ContextCompat
import java.text.SimpleDateFormat
import java.util.*

enum class SmsDeliveryMethod {
    DIRECT_SIM,
    NATIVE_APP_INTENT,
    FAILED
}

data class SmsDispatchResult(
    val isSuccess: Boolean,
    val method: SmsDeliveryMethod,
    val message: String,
    val formattedMessage: String
)

object SmsDispatcher {
    private const val TAG = "SafeVision_Sms"

    /**
     * Builds a comprehensive, accessible Emergency SOS text message.
     */
    fun buildEmergencyMessage(
        userName: String?,
        latitude: Double?,
        longitude: Double?,
        address: String?
    ): String {
        val sender = if (!userName.isNullOrBlank()) userName.trim() else "SafeVision AI User"
        val timeStr = SimpleDateFormat("hh:mm a, dd MMM yyyy", Locale.getDefault()).format(Date())

        val locationText = when {
            !address.isNullOrBlank() -> address.trim()
            latitude != null && longitude != null && latitude != 0.0 && longitude != 0.0 ->
                "GPS (${String.format(Locale.US, "%.5f", latitude)}, ${String.format(Locale.US, "%.5f", longitude)})"
            else -> "Location unavailable"
        }

        val mapLink = if (latitude != null && longitude != null && latitude != 0.0 && longitude != 0.0) {
            "https://maps.google.com/?q=${String.format(Locale.US, "%.6f", latitude)},${String.format(Locale.US, "%.6f", longitude)}"
        } else {
            null
        }

        val sb = StringBuilder()
        sb.append("EMERGENCY SOS ALERT!\n")
        sb.append("$sender needs immediate assistance!\n\n")
        sb.append("Location: $locationText\n")
        if (mapLink != null) {
            sb.append("Live Map: $mapLink\n")
        }
        sb.append("Time: $timeStr\n")
        sb.append("- Sent via SafeVision AI")

        return sb.toString()
    }

    /**
     * Dispatches real SMS directly using device SIM card if permission is granted.
     */
    fun dispatchEmergencySms(
        context: Context,
        recipientPhoneNumber: String,
        userName: String?,
        latitude: Double?,
        longitude: Double?,
        address: String?
    ): SmsDispatchResult {
        val cleanNumber = recipientPhoneNumber.replace(Regex("[\\s\\-\\(\\)]"), "").trim()
        if (cleanNumber.isBlank()) {
            return SmsDispatchResult(
                isSuccess = false,
                method = SmsDeliveryMethod.FAILED,
                message = "Invalid or empty recipient phone number.",
                formattedMessage = ""
            )
        }

        val formattedMessage = buildEmergencyMessage(userName, latitude, longitude, address)

        val hasSendSmsPermission = ContextCompat.checkSelfPermission(
            context,
            Manifest.permission.SEND_SMS
        ) == PackageManager.PERMISSION_GRANTED

        if (!hasSendSmsPermission) {
            Log.w(TAG, "SEND_SMS permission not granted. Requesting native app fallback.")
            return SmsDispatchResult(
                isSuccess = false,
                method = SmsDeliveryMethod.NATIVE_APP_INTENT,
                message = "SEND_SMS permission not granted.",
                formattedMessage = formattedMessage
            )
        }

        return try {
            val smsManager: SmsManager = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                context.getSystemService(SmsManager::class.java)
            } else {
                @Suppress("DEPRECATION")
                SmsManager.getDefault()
            }

            val parts = smsManager.divideMessage(formattedMessage)
            if (parts.size > 1) {
                smsManager.sendMultipartTextMessage(cleanNumber, null, parts, null, null)
            } else {
                smsManager.sendTextMessage(cleanNumber, null, formattedMessage, null, null)
            }

            Log.i(TAG, "EMERGENCY_SMS_DISPATCHED: Successfully sent via SIM to $cleanNumber (${parts.size} parts)")
            SmsDispatchResult(
                isSuccess = true,
                method = SmsDeliveryMethod.DIRECT_SIM,
                message = "Emergency SMS sent directly via SIM card to $cleanNumber.",
                formattedMessage = formattedMessage
            )
        } catch (e: Exception) {
            Log.e(TAG, "Failed sending direct SIM SMS: ${e.message}", e)
            SmsDispatchResult(
                isSuccess = false,
                method = SmsDeliveryMethod.NATIVE_APP_INTENT,
                message = "SIM dispatch error: ${e.message}",
                formattedMessage = formattedMessage
            )
        }
    }

    /**
     * Creates an Intent to launch native SMS messaging app with prefilled text and recipient.
     */
    fun createSmsAppIntent(recipientPhoneNumber: String, messageText: String): Intent {
        val cleanNumber = recipientPhoneNumber.replace(Regex("[\\s\\-\\(\\)]"), "").trim()
        val uri = Uri.parse("smsto:$cleanNumber")
        return Intent(Intent.ACTION_SENDTO, uri).apply {
            putExtra("sms_body", messageText)
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        }
    }
}
