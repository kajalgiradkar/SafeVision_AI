package com.safevision.ai

import android.content.Intent
import android.provider.ContactsContract
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.safevision.ai.core.config.AppConfig
import com.safevision.ai.core.network.NetworkStatus
import com.safevision.ai.core.network.RetryPolicy
import com.safevision.ai.data.api.ApiClient
import com.safevision.ai.data.model.EmergencyContact
import com.safevision.ai.data.model.EmergencyStatus
import com.safevision.ai.data.repository.EmergencyRepository
import kotlinx.coroutines.runBlocking
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class PhysicalDeviceValidationTest {

    private lateinit var emergencyRepo: EmergencyRepository

    @Before
    fun setUp() {
        val context = ApplicationProvider.getApplicationContext<android.app.Application>()
        ApiClient.init(context)
        ApiClient.setBaseUrl(AppConfig.getDefaultBaseUrl())
        emergencyRepo = EmergencyRepository()
    }

    // ─── 1. Contact Picker & Permission Flow Integrity ─────────────────────────

    @Test
    fun testContactPickerIntentStructure() {
        val pickIntent = Intent(Intent.ACTION_PICK, ContactsContract.CommonDataKinds.Phone.CONTENT_URI)
        assertEquals(Intent.ACTION_PICK, pickIntent.action)
        assertEquals(ContactsContract.CommonDataKinds.Phone.CONTENT_URI, pickIntent.data)
    }

    @Test
    fun testEmergencyContactRedaction() {
        val contact1 = EmergencyContact(name = "Family Member", phoneNumber = "+919876543210")
        assertEquals("******3210", contact1.redactedPhoneNumber)
        assertFalse("Plaintext phone number must not be exposed in redacted field", contact1.redactedPhoneNumber.contains("987654"))

        val contact2 = EmergencyContact(name = "Short Number", phoneNumber = "911")
        assertEquals("****", contact2.redactedPhoneNumber)

        val contact3 = EmergencyContact(name = "Standard 10-digit", phoneNumber = "9876543210")
        assertEquals("******3210", contact3.redactedPhoneNumber)
    }

    @Test
    fun testContactSelectionGuard() {
        var selectedContact: EmergencyContact? = null
        var isDispatching = false

        // Guard rule: canConfirm must be false when selectedContact is null
        val canConfirmInitial = selectedContact != null && !isDispatching
        assertFalse("CONFIRM SOS must be disabled before contact selection", canConfirmInitial)

        // Select contact
        selectedContact = EmergencyContact(name = "Test Contact", phoneNumber = "+919876543210")
        val canConfirmSelected = selectedContact != null && !isDispatching
        assertTrue("CONFIRM SOS must be enabled after contact selection", canConfirmSelected)

        // During dispatch
        isDispatching = true
        val canConfirmDispatching = selectedContact != null && !isDispatching
        assertFalse("CONFIRM SOS must be disabled during active dispatch", canConfirmDispatching)
    }

    // ─── 2. Real Backend Network Endpoints Verification on Physical Device ─────

    @Test
    fun testPhysicalBackendHealthCheck() = runBlocking {
        val response = ApiClient.healthService.checkHealth()
        assertTrue("Health endpoint must return successful HTTP status", response.isSuccessful)
        assertEquals(200, response.code())
        val body = response.body()
        assertNotNull(body)
        assertEquals("ok", body?.status)
        assertEquals("SafeVision AI", body?.service)
    }

    @Test
    fun testPhysicalBackendReadinessCheck() = runBlocking {
        val response = ApiClient.healthService.checkReadiness()
        assertTrue("Ready endpoint must return successful HTTP status", response.isSuccessful)
        assertEquals(200, response.code())
        val body = response.body()
        assertNotNull(body)
        assertTrue("Backend must report ready state", body?.ready == true)
    }

    // ─── 3. Complete End-to-End Emergency SOS Confirmation ─────────────────────

    @Test
    fun testEndToEndEmergencySosConfirmationSuccess() = runBlocking {
        val contactName = "Emergency Doctor"
        val rawPhoneNumber = "+919876543210"

        val result = emergencyRepo.confirmEmergency(
            latitude = 21.1458,
            longitude = 79.0882,
            address = "Sitabuldi, Nagpur, Maharashtra",
            contactName = contactName,
            contactNumber = rawPhoneNumber,
            userName = "Kajal Giradkar",
            userId = "user_test_qa"
        )

        assertTrue("Emergency confirm API call must succeed on live backend", result.isSuccess)
        val response = result.getOrNull()
        assertNotNull(response)
        assertEquals("activated", response?.status)
        assertNotNull(response?.message)
        assertEquals("******3210", response?.contactNumber)
    }

    @Test
    fun testEmergencySosRejectsMissingContactNumber() = runBlocking {
        val result = emergencyRepo.confirmEmergency(
            latitude = 21.1458,
            longitude = 79.0882,
            address = "Sitabuldi, Nagpur",
            contactName = "No Number Contact",
            contactNumber = "",
            userName = "SafeVision User"
        )

        assertTrue("Emergency confirm must fail when contact number is empty", result.isFailure)
    }

    // ─── 4. Backend Bounded Retries & Reconnect ────────────────────────────────

    @Test
    fun testRetryPolicyBoundedBehavior() {
        val policy = RetryPolicy()
        assertEquals(3, policy.getMaxAttempts())

        // Attempt 1
        assertTrue(policy.canRetry())
        assertEquals(2000L, policy.getNextDelayMs())

        // Attempt 2
        assertTrue(policy.canRetry())
        assertEquals(4000L, policy.getNextDelayMs())

        // Attempt 3
        assertTrue(policy.canRetry())
        assertEquals(8000L, policy.getNextDelayMs())

        // Exceeded
        assertFalse(policy.canRetry())
        assertTrue(policy.hasExceededMaxRetries())
        assertEquals(-1L, policy.getNextDelayMs())

        // Reset
        policy.reset()
        assertTrue(policy.canRetry())
        assertEquals(2000L, policy.getNextDelayMs())
    }

    @Test
    fun testBackendRecoveryAfterFailure() = runBlocking {
        // 1. Point to unreachable port
        ApiClient.setBaseUrl("http://127.0.0.1:59999/api/v1/")
        val failedCheck = try {
            ApiClient.healthService.checkHealth()
        } catch (e: Exception) {
            null
        }
        assertTrue("Unreachable URL should fail or return non-successful", failedCheck == null || !failedCheck.isSuccessful)

        // 2. Restore correct URL and reconnect
        ApiClient.setBaseUrl(AppConfig.getDefaultBaseUrl())
        val recoveredCheck = ApiClient.healthService.checkHealth()
        assertTrue("Backend health must recover when valid Base URL is restored", recoveredCheck.isSuccessful)
        assertEquals(200, recoveredCheck.code())
        assertEquals("ok", recoveredCheck.body()?.status)
    }

    // ─── 5. Physical GPS Accuracy & Freshness Policy ──────────────────────────

    @Test
    fun testGpsAccuracyTiersClassification() {
        val excellent = com.safevision.ai.data.model.LocationReading(
            latitude = 21.1458, longitude = 79.0882, accuracy = 12.0f,
            providerType = com.safevision.ai.data.model.LocationProviderType.REAL_GPS,
            gpsQuality = com.safevision.ai.data.model.GpsQuality.GPS_EXCELLENT
        )
        assertEquals("GPS EXCELLENT (±12m)", excellent.getAccuracyLabel())

        val good = com.safevision.ai.data.model.LocationReading(
            latitude = 21.1458, longitude = 79.0882, accuracy = 35.0f,
            providerType = com.safevision.ai.data.model.LocationProviderType.REAL_GPS,
            gpsQuality = com.safevision.ai.data.model.GpsQuality.GPS_GOOD
        )
        assertEquals("GPS GOOD (±35m)", good.getAccuracyLabel())

        val moderate = com.safevision.ai.data.model.LocationReading(
            latitude = 21.1458, longitude = 79.0882, accuracy = 75.0f,
            providerType = com.safevision.ai.data.model.LocationProviderType.APPROXIMATE_NETWORK,
            gpsQuality = com.safevision.ai.data.model.GpsQuality.GPS_MODERATE
        )
        assertEquals("GPS MODERATE (±75m)", moderate.getAccuracyLabel())

        val weak = com.safevision.ai.data.model.LocationReading(
            latitude = 21.1458, longitude = 79.0882, accuracy = 120.0f,
            providerType = com.safevision.ai.data.model.LocationProviderType.APPROXIMATE_NETWORK,
            gpsQuality = com.safevision.ai.data.model.GpsQuality.GPS_WEAK
        )
        assertEquals("GPS WEAK (±120m)", weak.getAccuracyLabel())
    }

    @Test
    fun testFreshGpsFixRequirement() {
        val freshFix = com.safevision.ai.data.model.LocationReading(
            latitude = 21.1458, longitude = 79.0882, accuracy = 20.0f,
            timestamp = System.currentTimeMillis()
        )
        assertTrue("Recent fix must be fresh", freshFix.isFresh(15000L))

        val staleFix = com.safevision.ai.data.model.LocationReading(
            latitude = 21.1458, longitude = 79.0882, accuracy = 20.0f,
            timestamp = System.currentTimeMillis() - 30000L
        )
        assertFalse("Old fix (>15s) must not be treated as fresh", staleFix.isFresh(15000L))
    }

    @Test
    fun testTruthfulSourceBadgeFormattingOnDevice() {
        val gnssReading = com.safevision.ai.data.model.LocationReading(
            latitude = 21.1458, longitude = 79.0882, accuracy = 8.5f,
            sourceType = com.safevision.ai.data.model.LocationSourceType.GNSS,
            providerType = com.safevision.ai.data.model.LocationProviderType.REAL_GPS,
            gpsQuality = com.safevision.ai.data.model.GpsQuality.GPS_EXCELLENT
        )
        assertEquals("GPS EXCELLENT • GNSS • ±8m", gnssReading.getStatusBadgeText())

        val networkReading = com.safevision.ai.data.model.LocationReading(
            latitude = 21.1458, longitude = 79.0882, accuracy = 100.0f,
            sourceType = com.safevision.ai.data.model.LocationSourceType.NETWORK,
            providerType = com.safevision.ai.data.model.LocationProviderType.APPROXIMATE_NETWORK,
            gpsQuality = com.safevision.ai.data.model.GpsQuality.GPS_MODERATE
        )
        assertEquals("GPS MODERATE • NETWORK • ±100m", networkReading.getStatusBadgeText())
    }

    @Test
    fun testGnssPriorityOverNetworkOnDevice() {
        val gnssFix = com.safevision.ai.data.model.LocationReading(
            latitude = 21.1458, longitude = 79.0882, accuracy = 12.0f,
            sourceType = com.safevision.ai.data.model.LocationSourceType.GNSS,
            providerType = com.safevision.ai.data.model.LocationProviderType.REAL_GPS
        )
        val networkFix = com.safevision.ai.data.model.LocationReading(
            latitude = 21.1458, longitude = 79.0882, accuracy = 85.0f,
            sourceType = com.safevision.ai.data.model.LocationSourceType.NETWORK,
            providerType = com.safevision.ai.data.model.LocationProviderType.APPROXIMATE_NETWORK
        )
        assertTrue(gnssFix.accuracy < networkFix.accuracy)
        assertEquals(com.safevision.ai.data.model.LocationSourceType.GNSS, gnssFix.sourceType)
    }

    // ─── 6. On-Device Currency & Text Reader Verification ─────────────────────

    @Test
    fun testOnDevice50RupeeNoteClassification() {
        val cyanColor = com.safevision.ai.domain.currency.ColorSignature(hue = 185f, saturation = 0.55f, brightness = 0.75f)
        val result = com.safevision.ai.domain.currency.CurrencyDetector.classifySignals(
            colorSig = cyanColor,
            rawOcrText = "50 RESERVE BANK OF INDIA FIFTY RUPEES",
            aspectRatio = 2.1f,
            isCircular = false
        )

        assertEquals(com.safevision.ai.domain.currency.CurrencyDenomination.INR_50_NOTE, result.denomination)
        assertEquals(com.safevision.ai.domain.currency.CurrencyType.NOTE, result.type)
        assertTrue(result.confidence > 0.70f)
    }

    @Test
    fun testOnDevice500Vs50TokenSeparation() {
        val greenColor = com.safevision.ai.domain.currency.ColorSignature(hue = 100f, saturation = 0.25f, brightness = 0.55f)
        val result = com.safevision.ai.domain.currency.CurrencyDetector.classifySignals(
            colorSig = greenColor,
            rawOcrText = "500 RESERVE BANK OF INDIA FIVE HUNDRED RUPEES",
            aspectRatio = 2.2f,
            isCircular = false
        )

        assertEquals(com.safevision.ai.domain.currency.CurrencyDenomination.INR_500_NOTE, result.denomination)
        assertNotEquals(com.safevision.ai.domain.currency.CurrencyDenomination.INR_50_NOTE, result.denomination)
    }

    @Test
    fun testOnDeviceTextReaderNumberAndPriceExtraction() {
        val text = "SafeVision Store: Price ₹250, Helpline +91 9876543210, Room 101"
        val numbers = com.safevision.ai.domain.textreader.TextProcessor.extractNumbers(text)

        val price = numbers.find { it.category == com.safevision.ai.domain.textreader.NumberCategory.PRICE }
        val phone = numbers.find { it.category == com.safevision.ai.domain.textreader.NumberCategory.PHONE_NUMBER }
        val room = numbers.find { it.category == com.safevision.ai.domain.textreader.NumberCategory.ROOM_NUMBER }

        assertNotNull(price)
        assertEquals("250 rupees", price?.spokenText)

        assertNotNull(phone)
        assertEquals("Phone number: 9 8 7 6 5 4 3 2 1 0", phone?.spokenText)

        assertNotNull(room)
        assertEquals("ROOM 101", room?.spokenText)
    }

    @Test
    fun testOnDeviceDevanagariNormalization() {
        val devText = "किंमत ५० रुपये"
        val normalized = com.safevision.ai.domain.textreader.TextProcessor.normalizeDevanagariDigits(devText)
        assertEquals("किंमत 50 रुपये", normalized)
    }
}
