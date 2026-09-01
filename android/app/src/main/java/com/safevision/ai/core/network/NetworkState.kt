package com.safevision.ai.core.network

import com.safevision.ai.data.model.AppLanguage

enum class NetworkTransport {
    NONE,
    WIFI,
    CELLULAR,
    ETHERNET,
    OTHER;

    val displayName: String
        get() = when (this) {
            NONE -> "NONE"
            WIFI -> "WIFI"
            CELLULAR -> "CELLULAR"
            ETHERNET -> "ETHERNET"
            OTHER -> "OTHER"
        }
}

enum class NetworkStatus {
    DEVICE_OFFLINE,
    WIFI_AVAILABLE_NO_INTERNET,
    INTERNET_AVAILABLE,
    CONNECTING,
    SERVER_UNREACHABLE,
    SERVER_TIMEOUT,
    HTTP_ERROR,
    BACKEND_READY,
    BACKEND_DEGRADED;

    fun getActionableMessage(language: AppLanguage = AppLanguage.ENGLISH): String {
        return when (this) {
            DEVICE_OFFLINE -> when (language) {
                AppLanguage.ENGLISH -> "No network connected. Please enable Wi-Fi or mobile data."
                AppLanguage.HINDI -> "कोई नेटवर्क कनेक्ट नहीं है। कृपया वाई-फ़ाई या मोबाइल डेटा चालू करें।"
                AppLanguage.MARATHI -> "कोणतेही नेटवर्क कनेक्ट नाही. कृपया वाय-फाय किंवा मोबाइल डेटा सुरू करा."
            }
            WIFI_AVAILABLE_NO_INTERNET -> when (language) {
                AppLanguage.ENGLISH -> "Wi-Fi connected, but no internet access detected."
                AppLanguage.HINDI -> "वाई-फ़ाई कनेक्ट है, लेकिन इंटरनेट उपलब्ध नहीं है।"
                AppLanguage.MARATHI -> "वाय-फाय कनेक्ट आहे, परंतु इंटरनेट उपलब्ध नाही."
            }
            INTERNET_AVAILABLE -> when (language) {
                AppLanguage.ENGLISH -> "Internet connected. Connecting to SafeVision server..."
                AppLanguage.HINDI -> "इंटरनेट कनेक्ट है। सर्वर से जुड़ रहे हैं..."
                AppLanguage.MARATHI -> "इंटरनेट कनेक्ट आहे. सर्व्हरशी जोडत आहे..."
            }
            CONNECTING -> when (language) {
                AppLanguage.ENGLISH -> "Connecting to SafeVision server..."
                AppLanguage.HINDI -> "सुरक्षित विज़न सर्वर से जुड़ रहे हैं..."
                AppLanguage.MARATHI -> "सर्व्हरशी कनेक्ट करत आहे..."
            }
            SERVER_UNREACHABLE -> when (language) {
                AppLanguage.ENGLISH -> "Device online, but cannot reach SafeVision server. Auto-reconnecting..."
                AppLanguage.HINDI -> "डिवाइस ऑनलाइन है, पर सर्वर से संपर्क नहीं हो पा रहा है। पुनः प्रयास जारी है..."
                AppLanguage.MARATHI -> "डिव्हाइस ऑनलाइन आहे, पण सर्व्हरशी संपर्क होत नाही. पुन्हा प्रयत्न करत आहे..."
            }
            SERVER_TIMEOUT -> when (language) {
                AppLanguage.ENGLISH -> "Server request timed out. Retrying..."
                AppLanguage.HINDI -> "सर्वर का समय समाप्त हो गया। पुनः प्रयास जारी है..."
                AppLanguage.MARATHI -> "सर्व्हर वेळ संपली. पुन्हा प्रयत्न करत आहे..."
            }
            HTTP_ERROR -> when (language) {
                AppLanguage.ENGLISH -> "SafeVision server returned an unexpected error."
                AppLanguage.HINDI -> "सर्वर में कुछ समस्या आई है।"
                AppLanguage.MARATHI -> "सर्व्हरमध्ये त्रुटी आढळली."
            }
            BACKEND_READY -> when (language) {
                AppLanguage.ENGLISH -> "SafeVision AI Ready. Connected to server."
                AppLanguage.HINDI -> "सेफविज़न एआई तैयार है। सर्वर से जुड़ा हुआ है।"
                AppLanguage.MARATHI -> "सेफव्हिजन एआय तयार आहे. सर्व्हर कनेक्ट झाले आहे."
            }
            BACKEND_DEGRADED -> when (language) {
                AppLanguage.ENGLISH -> "SafeVision AI connected with degraded navigation services."
                AppLanguage.HINDI -> "सेफविज़न एआई सीमित सेवाओं के साथ कनेक्ट है।"
                AppLanguage.MARATHI -> "सेफव्हिजन एआय मर्यादित सेवेसह कनेक्ट आहे."
            }
        }
    }
}

data class NetworkState(
    val status: NetworkStatus = NetworkStatus.CONNECTING,
    val transport: NetworkTransport = NetworkTransport.NONE,
    val isNetworkConnected: Boolean = false,
    val isInternetValidated: Boolean = false,
    val isBackendReachable: Boolean = false,
    val lastHttpStatus: Int = 0,
    val errorMessage: String? = null,
    val lastCheckedTimeMs: Long = 0L,
    val lastSuccessTimeMs: Long = 0L,
    val retryAttempt: Int = 0,
    val resolvedBaseUrl: String = ""
) {
    val isOperational: Boolean
        get() = isBackendReachable || status == NetworkStatus.BACKEND_READY || status == NetworkStatus.BACKEND_DEGRADED

    val compositeStatusLabel: String
        get() = when {
            !isNetworkConnected -> "NO NETWORK"
            isNetworkConnected && !isInternetValidated && status == NetworkStatus.WIFI_AVAILABLE_NO_INTERNET -> "WIFI (NO INTERNET)"
            isNetworkConnected && isBackendReachable -> "DEVICE ONLINE + BACKEND CONNECTED"
            isNetworkConnected && !isBackendReachable -> "DEVICE ONLINE + BACKEND UNREACHABLE"
            else -> status.name
        }
}

