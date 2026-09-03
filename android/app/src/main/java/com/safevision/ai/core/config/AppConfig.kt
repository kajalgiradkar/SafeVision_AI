package com.safevision.ai.core.config

import android.net.Uri
import android.util.Log
import com.safevision.ai.BuildConfig

object AppConfig {

    private const val TAG = "SafeVision_Config"

    const val DEFAULT_EMULATOR_URL = "http://10.0.2.2:8000/api/v1/"
    const val DEFAULT_PHYSICAL_DEVICE_URL = "https://safevision-ai.onrender.com/api/v1/"
    const val DEFAULT_PRODUCTION_URL = "https://safevision-ai.onrender.com/api/v1/"

    /**
     * Checks if the active runtime environment is an Android Emulator.
     */
    fun isRunningOnEmulator(): Boolean {
        val fp = android.os.Build.FINGERPRINT ?: ""
        val model = android.os.Build.MODEL ?: ""
        val brand = android.os.Build.BRAND ?: ""
        val dev = android.os.Build.DEVICE ?: ""
        val prod = android.os.Build.PRODUCT ?: ""
        val hardware = android.os.Build.HARDWARE ?: ""
        return fp.startsWith("generic")
                || fp.startsWith("unknown")
                || model.contains("google_sdk", ignoreCase = true)
                || model.contains("Emulator", ignoreCase = true)
                || model.contains("Android SDK built for", ignoreCase = true)
                || (brand.startsWith("generic") && dev.startsWith("generic"))
                || prod.contains("sdk")
                || hardware.contains("goldfish")
                || hardware.contains("ranchu")
    }

    /**
     * Returns the standard default Base URL based on the active build variant.
     */
    fun getDefaultBaseUrl(): String {
        val configuredUrl = if (BuildConfig.DEBUG) {
            if (BuildConfig.DEBUG_API_BASE_URL.isNotBlank()) {
                BuildConfig.DEBUG_API_BASE_URL
            } else if (isRunningOnEmulator()) {
                DEFAULT_EMULATOR_URL
            } else {
                DEFAULT_PHYSICAL_DEVICE_URL
            }
        } else {
            BuildConfig.RELEASE_API_BASE_URL.ifBlank { DEFAULT_PRODUCTION_URL }
        }
        return normalizeBaseUrl(configuredUrl)
    }

    /**
     * Normalizes an API base URL ensuring:
     * - Protocol prefix (http:// or https://)
     * - Exactly one /api/v1/ path segment
     * - Mandatory trailing slash
     * - Strips duplicate slashes
     */
    fun normalizeBaseUrl(rawUrl: String): String {
        var url = rawUrl.trim()
        if (url.isBlank()) {
            return if (BuildConfig.DEBUG) DEFAULT_EMULATOR_URL else DEFAULT_PRODUCTION_URL
        }

        // Add scheme if omitted
        if (!url.startsWith("http://", ignoreCase = true) && !url.startsWith("https://", ignoreCase = true)) {
            url = if (BuildConfig.DEBUG && (isLocalhostOrLan(url))) {
                "http://$url"
            } else {
                "https://$url"
            }
        }

        // Remove trailing slashes temporarily for path normalization
        while (url.endsWith("/")) {
            url = url.substring(0, url.length - 1)
        }

        // Handle /api/v1 deduplication or insertion
        if (url.endsWith("/api/v1/api/v1", ignoreCase = true)) {
            url = url.substring(0, url.length - "/api/v1".length)
        } else if (url.endsWith("/api/v1", ignoreCase = true)) {
            // Already has /api/v1
        } else if (url.endsWith("/api", ignoreCase = true)) {
            url = "$url/v1"
        } else {
            url = "$url/api/v1"
        }

        // Ensure single trailing slash
        return "$url/"
    }

    fun isLocalhost(url: String): Boolean {
        val host = extractHost(url)
        return host.equals("localhost", ignoreCase = true) ||
                host == "127.0.0.1" ||
                host == "10.0.2.2" ||
                host == "::1" ||
                host == "0.0.0.0"
    }

    fun isPrivateLan(url: String): Boolean {
        val host = extractHost(url)
        if (host == "10.0.2.2" || isLocalhost(url)) return false
        if (host.startsWith("192.168.")) return true
        if (host.startsWith("10.")) return true
        if (host.matches(Regex("""^172\.(1[6-9]|2[0-9]|3[0-1])\..*"""))) return true
        return false
    }

    private fun isLocalhostOrLan(url: String): Boolean {
        val clean = url.removePrefix("http://").removePrefix("https://").substringBefore("/").substringBefore(":")
        return clean.equals("localhost", ignoreCase = true) ||
                clean == "127.0.0.1" ||
                clean == "10.0.2.2" ||
                clean.startsWith("192.168.") ||
                clean.startsWith("10.") ||
                clean.matches(Regex("""^172\.(1[6-9]|2[0-9]|3[0-1])\..*"""))
    }

    fun isHttps(url: String): Boolean {
        return url.startsWith("https://", ignoreCase = true)
    }

    fun isProductionReady(url: String): Boolean {
        return isHttps(url) && !isLocalhost(url) && !isPrivateLan(url)
    }

    fun extractHost(url: String): String {
        return try {
            val uri = Uri.parse(url)
            uri.host ?: url.removePrefix("http://").removePrefix("https://").substringBefore("/").substringBefore(":")
        } catch (_: Exception) {
            url.removePrefix("http://").removePrefix("https://").substringBefore("/").substringBefore(":")
        }
    }

    /**
     * Prints a structured startup and debug diagnostic banner.
     */
    fun logStartupConfiguration(currentUrl: String) {
        val variant = if (isDebug) "DEBUG" else "RELEASE"
        val isLocal = isLocalhost(currentUrl)
        val isLan = isPrivateLan(currentUrl)
        val https = isHttps(currentUrl)
        val prodReady = isProductionReady(currentUrl)

        Log.i(TAG, "============================================================")
        Log.i(TAG, "           SAFEVISION AI - NETWORK CONFIGURATION            ")
        Log.i(TAG, "============================================================")
        Log.i(TAG, " Build Variant        : $variant")
        Log.i(TAG, " Resolved Base URL    : $currentUrl")
        Log.i(TAG, " Protocol             : ${if (https) "HTTPS (Secure)" else "HTTP (Cleartext)"}")
        Log.i(TAG, " Is Localhost/Loopback: $isLocal")
        Log.i(TAG, " Is Private LAN Host  : $isLan")
        Log.i(TAG, " Production Ready     : ${if (prodReady) "YES" else "NO (Dev/LAN URL in use)"}")
        Log.i(TAG, "============================================================")

        if (!isDebug && !prodReady) {
            Log.e(TAG, "SECURITY CRITICAL: Release build is using non-production or non-HTTPS URL: '$currentUrl'")
        }
    }

    /**
     * Checks whether the current active build is a Debug variant.
     */
    val isDebug: Boolean
        get() = BuildConfig.DEBUG
}

