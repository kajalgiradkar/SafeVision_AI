package com.safevision.ai

import com.safevision.ai.core.config.AppConfig
import com.safevision.ai.core.network.NetworkState
import com.safevision.ai.core.network.NetworkStatus
import com.safevision.ai.core.network.NetworkTransport
import com.safevision.ai.core.network.RetryPolicy
import com.safevision.ai.data.model.AppLanguage
import org.junit.Assert.*
import org.junit.Test

class NetworkArchitectureTest {

    @Test
    fun testBaseUrlNormalization() {
        // 1. Appends /api/v1/ and trailing slash if omitted
        val raw1 = "http://192.168.1.50:8000"
        assertEquals("http://192.168.1.50:8000/api/v1/", AppConfig.normalizeBaseUrl(raw1))

        // 2. Normalizes trailing slash when /api/v1 already present
        val raw2 = "http://10.0.2.2:8000/api/v1"
        assertEquals("http://10.0.2.2:8000/api/v1/", AppConfig.normalizeBaseUrl(raw2))

        // 3. Deduplicates accidental /api/v1/api/v1
        val raw3 = "https://api.safevision.ai/api/v1/api/v1/"
        assertEquals("https://api.safevision.ai/api/v1/", AppConfig.normalizeBaseUrl(raw3))

        // 4. Fixes /api into /api/v1/
        val raw4 = "https://api.safevision.ai/api"
        assertEquals("https://api.safevision.ai/api/v1/", AppConfig.normalizeBaseUrl(raw4))
    }

    @Test
    fun testUrlClassification() {
        // Localhost / Emulator
        assertTrue(AppConfig.isLocalhost("http://127.0.0.1:8000/api/v1/"))
        assertTrue(AppConfig.isLocalhost("http://localhost:8000/api/v1/"))
        assertTrue(AppConfig.isLocalhost("http://10.0.2.2:8000/api/v1/"))
        assertFalse(AppConfig.isLocalhost("https://api.safevision.ai/api/v1/"))

        // Private LAN
        assertTrue(AppConfig.isPrivateLan("http://192.168.1.100:8000/api/v1/"))
        assertTrue(AppConfig.isPrivateLan("http://10.101.83.181:8000/api/v1/"))
        assertFalse(AppConfig.isPrivateLan("http://10.0.2.2:8000/api/v1/")) // 10.0.2.2 is emulator loopback
        assertFalse(AppConfig.isPrivateLan("https://api.safevision.ai/api/v1/"))

        // HTTPS & Production Ready
        assertTrue(AppConfig.isHttps("https://api.safevision.ai/api/v1/"))
        assertFalse(AppConfig.isHttps("http://192.168.1.50:8000/api/v1/"))

        assertTrue(AppConfig.isProductionReady("https://api.safevision.ai/api/v1/"))
        assertFalse(AppConfig.isProductionReady("http://10.0.2.2:8000/api/v1/"))
        assertFalse(AppConfig.isProductionReady("http://192.168.1.50:8000/api/v1/"))
        assertFalse(AppConfig.isProductionReady("http://localhost:8000/api/v1/"))
    }

    @Test
    fun testNetworkCompositeStatus() {
        val noNet = NetworkState(isNetworkConnected = false)
        assertEquals("NO NETWORK", noNet.compositeStatusLabel)

        val connectedHealthy = NetworkState(
            isNetworkConnected = true,
            isBackendReachable = true,
            status = NetworkStatus.BACKEND_READY
        )
        assertEquals("DEVICE ONLINE + BACKEND CONNECTED", connectedHealthy.compositeStatusLabel)

        val connectedUnreachable = NetworkState(
            isNetworkConnected = true,
            isBackendReachable = false,
            status = NetworkStatus.SERVER_UNREACHABLE
        )
        assertEquals("DEVICE ONLINE + BACKEND UNREACHABLE", connectedUnreachable.compositeStatusLabel)

        val wifiNoInternet = NetworkState(
            isNetworkConnected = true,
            isInternetValidated = false,
            status = NetworkStatus.WIFI_AVAILABLE_NO_INTERNET
        )
        assertEquals("WIFI (NO INTERNET)", wifiNoInternet.compositeStatusLabel)
    }

    @Test
    fun testRetryPolicyExponentialBackoff() {
        val policy = RetryPolicy(initialDelayMs = 2000L, maxDelayMs = 10000L, multiplier = 2.0)

        assertTrue(policy.canRetry())
        assertEquals(2000L, policy.getNextDelayMs()) // 2s (attempt 1)
        assertTrue(policy.canRetry())
        assertEquals(4000L, policy.getNextDelayMs()) // 4s (attempt 2)
        assertTrue(policy.canRetry())
        assertEquals(8000L, policy.getNextDelayMs()) // 8s (attempt 3)

        assertFalse(policy.canRetry())
        assertTrue(policy.hasExceededMaxRetries())
        assertEquals(-1L, policy.getNextDelayMs())    // Exceeded max attempts, returns -1

        policy.reset()
        assertTrue(policy.canRetry())
        assertEquals(2000L, policy.getNextDelayMs()) // resets back to 2s
    }

    @Test
    fun testNetworkStatusActionableMessages() {
        val offlineEn = NetworkStatus.DEVICE_OFFLINE.getActionableMessage(AppLanguage.ENGLISH)
        assertTrue(offlineEn.contains("network", ignoreCase = true))

        val offlineHi = NetworkStatus.DEVICE_OFFLINE.getActionableMessage(AppLanguage.HINDI)
        assertTrue(offlineHi.contains("नेटवर्क", ignoreCase = true))

        val offlineMr = NetworkStatus.DEVICE_OFFLINE.getActionableMessage(AppLanguage.MARATHI)
        assertTrue(offlineMr.contains("नेटवर्क", ignoreCase = true))

        val readyEn = NetworkStatus.BACKEND_READY.getActionableMessage(AppLanguage.ENGLISH)
        assertTrue(readyEn.contains("Ready", ignoreCase = true))
    }
}

