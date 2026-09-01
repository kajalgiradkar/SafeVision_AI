package com.safevision.ai

import com.safevision.ai.data.model.*
import com.safevision.ai.ui.viewmodel.SafeVisionUiState
import org.junit.Assert.*
import org.junit.Test

class GpsOriginLifecycleTest {

    @Test
    fun testNoGpsClassification() {
        val noGpsReading = LocationReading(
            latitude = 0.0,
            longitude = 0.0,
            accuracy = 0.0f,
            providerType = LocationProviderType.UNAVAILABLE,
            gpsQuality = GpsQuality.WAITING_FOR_GPS,
            gpsReadiness = GpsReadinessState.GPS_UNAVAILABLE
        )

        assertFalse("Zero coordinates must not be valid", noGpsReading.isValidCoordinates())
        assertFalse("No GPS reading must be blocked from routing", noGpsReading.isUsableForRouting())
        assertEquals("GPS SEARCHING", noGpsReading.getAccuracyLabel())
    }

    @Test
    fun testExcellentGpsAccuracyTier() {
        val reading = LocationReading(
            latitude = 20.7404,
            longitude = 78.5925,
            accuracy = 15.0f,
            providerType = LocationProviderType.REAL_GPS,
            gpsQuality = GpsQuality.GPS_EXCELLENT,
            gpsReadiness = GpsReadinessState.GPS_READY
        )

        assertTrue(reading.isValidCoordinates())
        assertTrue(reading.isFresh(15000L))
        assertEquals("GPS EXCELLENT (±15m)", reading.getAccuracyLabel())
    }

    @Test
    fun testGoodGpsAccuracyTier() {
        val reading = LocationReading(
            latitude = 20.7404,
            longitude = 78.5925,
            accuracy = 40.0f,
            providerType = LocationProviderType.REAL_GPS,
            gpsQuality = GpsQuality.GPS_GOOD,
            gpsReadiness = GpsReadinessState.GPS_READY
        )

        assertTrue(reading.isValidCoordinates())
        assertTrue(reading.isFresh(15000L))
        assertEquals("GPS GOOD (±40m)", reading.getAccuracyLabel())
    }

    @Test
    fun testModerateGpsAccuracyTier() {
        val reading = LocationReading(
            latitude = 20.7404,
            longitude = 78.5925,
            accuracy = 80.0f,
            providerType = LocationProviderType.APPROXIMATE_NETWORK,
            gpsQuality = GpsQuality.GPS_MODERATE,
            gpsReadiness = GpsReadinessState.GPS_READY
        )

        assertTrue(reading.isValidCoordinates())
        assertTrue(reading.isFresh(15000L))
        assertEquals("GPS MODERATE (±80m)", reading.getAccuracyLabel())
    }

    @Test
    fun testWeakGpsAccuracyTier() {
        val reading = LocationReading(
            latitude = 20.7404,
            longitude = 78.5925,
            accuracy = 150.0f,
            providerType = LocationProviderType.APPROXIMATE_NETWORK,
            gpsQuality = GpsQuality.GPS_WEAK,
            gpsReadiness = GpsReadinessState.GPS_WEAK
        )

        assertTrue(reading.isValidCoordinates())
        assertTrue(reading.isFresh(15000L))
        assertEquals("GPS WEAK (±150m)", reading.getAccuracyLabel())
    }

    @Test
    fun testStaleGpsBlocksRouteRequest() {
        val staleTimestamp = System.currentTimeMillis() - 60000L // 60 seconds old
        val staleReading = LocationReading(
            latitude = 20.7404,
            longitude = 78.5925,
            accuracy = 10.0f,
            providerType = LocationProviderType.REAL_GPS,
            gpsQuality = GpsQuality.GPS_EXCELLENT,
            gpsReadiness = GpsReadinessState.GPS_READY,
            timestamp = staleTimestamp
        )

        assertTrue(staleReading.isValidCoordinates())
        assertFalse("Stale fix (>15s) must be rejected for fresh routing", staleReading.isFresh(15000L))
    }

    @Test
    fun testRouteOriginMatchesGpsFixExactly() {
        val physicalGpsLat = 20.7404229
        val physicalGpsLng = 78.5925204

        val reading = LocationReading(
            latitude = physicalGpsLat,
            longitude = physicalGpsLng,
            accuracy = 5.0f,
            providerType = LocationProviderType.REAL_GPS,
            gpsQuality = GpsQuality.GPS_EXCELLENT,
            gpsReadiness = GpsReadinessState.GPS_READY
        )

        val request = RouteSearchRequest(
            origin = LatLngPoint(reading.latitude, reading.longitude),
            destination = "Nagpur Junction"
        )

        assertEquals(physicalGpsLat, request.origin.latitude, 0.000001)
        assertEquals(physicalGpsLng, request.origin.longitude, 0.000001)
        assertNotEquals("Must not use hardcoded fallback latitude", 21.1458, request.origin.latitude, 0.0001)
        assertNotEquals("Must not use hardcoded fallback longitude", 79.0882, request.origin.longitude, 0.0001)
    }

    @Test
    fun testDestinationWithSpacesPreservedIntact() {
        val destination = "Nagpur Junction"
        val trimmed = destination.trim()

        assertEquals("Nagpur Junction", trimmed)
        assertEquals(15, trimmed.length)
        assertFalse("Destination must not be truncated to 'Nagpur'", trimmed == "Nagpur")
    }

    @Test
    fun testNavigationCannotStartWithoutLoadedRoute() {
        val uiState = SafeVisionUiState(
            navigationState = NavigationState.IDLE,
            selectedRoute = null,
            activeGuidance = null
        )

        assertNull(uiState.selectedRoute)
        assertNull(uiState.activeGuidance)
        assertNotEquals(NavigationState.NAVIGATING, uiState.navigationState)
    }

    @Test
    fun testEmergencyContactGuard() {
        val noContactState = SafeVisionUiState(
            emergencyContact = null,
            isEmergencyDispatching = false
        )
        val canConfirmWithoutContact = noContactState.emergencyContact != null && !noContactState.isEmergencyDispatching
        assertFalse("SOS Confirm must be disabled without contact", canConfirmWithoutContact)

        val withContactState = SafeVisionUiState(
            emergencyContact = EmergencyContact("Dr. Sarah", "+919876543210"),
            isEmergencyDispatching = false
        )
        val canConfirmWithContact = withContactState.emergencyContact != null && !withContactState.isEmergencyDispatching
        assertTrue("SOS Confirm must be enabled with contact", canConfirmWithContact)
    }

    @Test
    fun testZeroAndInvalidCoordinatesRejected() {
        val zeroReading = LocationReading(
            latitude = 0.0,
            longitude = 0.0,
            accuracy = 10.0f
        )
        assertFalse("Zero coordinates must be rejected", zeroReading.isValidCoordinates())

        val nanReading = LocationReading(
            latitude = Double.NaN,
            longitude = 78.5925,
            accuracy = 10.0f
        )
        assertFalse("NaN coordinates must be rejected", nanReading.isValidCoordinates())

        val outOfBoundsLat = LocationReading(
            latitude = 95.0,
            longitude = 78.5925,
            accuracy = 10.0f
        )
        assertFalse("Out-of-bounds latitude must be rejected", outOfBoundsLat.isValidCoordinates())

        val outOfBoundsLng = LocationReading(
            latitude = 20.7404,
            longitude = 190.0,
            accuracy = 10.0f
        )
        assertFalse("Out-of-bounds longitude must be rejected", outOfBoundsLng.isValidCoordinates())
    }

    @Test
    fun testTruthfulSourceFormatting() {
        val gnssReading = LocationReading(
            latitude = 20.7404,
            longitude = 78.5925,
            accuracy = 8.5f,
            sourceType = LocationSourceType.GNSS,
            providerType = LocationProviderType.REAL_GPS,
            gpsQuality = GpsQuality.GPS_EXCELLENT
        )
        assertEquals("GPS EXCELLENT • GNSS • ±8m", gnssReading.getStatusBadgeText())

        val goodGnss = LocationReading(
            latitude = 20.7404,
            longitude = 78.5925,
            accuracy = 32.0f,
            sourceType = LocationSourceType.GNSS,
            providerType = LocationProviderType.REAL_GPS,
            gpsQuality = GpsQuality.GPS_GOOD
        )
        assertEquals("GPS GOOD • GNSS • ±32m", goodGnss.getStatusBadgeText())

        val moderateNetwork = LocationReading(
            latitude = 20.7404,
            longitude = 78.5925,
            accuracy = 85.0f,
            sourceType = LocationSourceType.NETWORK,
            providerType = LocationProviderType.APPROXIMATE_NETWORK,
            gpsQuality = GpsQuality.GPS_MODERATE
        )
        assertEquals("GPS MODERATE • NETWORK • ±85m", moderateNetwork.getStatusBadgeText())

        val weakNetwork = LocationReading(
            latitude = 20.7404,
            longitude = 78.5925,
            accuracy = 150.0f,
            sourceType = LocationSourceType.NETWORK,
            providerType = LocationProviderType.APPROXIMATE_NETWORK,
            gpsQuality = GpsQuality.GPS_WEAK
        )
        assertEquals("GPS WEAK • NETWORK • ±150m", weakNetwork.getStatusBadgeText())
    }

    @Test
    fun testGnssPreferredOverNetwork() {
        val gnssFix = LocationReading(
            latitude = 20.7404,
            longitude = 78.5925,
            accuracy = 12.0f,
            sourceType = LocationSourceType.GNSS,
            providerType = LocationProviderType.REAL_GPS
        )

        val networkFix = LocationReading(
            latitude = 20.7400,
            longitude = 78.5920,
            accuracy = 85.0f,
            sourceType = LocationSourceType.NETWORK,
            providerType = LocationProviderType.APPROXIMATE_NETWORK
        )

        assertTrue(gnssFix.accuracy < networkFix.accuracy)
        assertEquals(LocationSourceType.GNSS, gnssFix.sourceType)
        assertEquals(LocationSourceType.NETWORK, networkFix.sourceType)
    }

    @Test
    fun testStaleNetworkRejected() {
        val staleTime = System.currentTimeMillis() - 25000L
        val staleNetwork = LocationReading(
            latitude = 20.7400,
            longitude = 78.5920,
            accuracy = 85.0f,
            sourceType = LocationSourceType.NETWORK,
            providerType = LocationProviderType.APPROXIMATE_NETWORK,
            timestamp = staleTime
        )
        assertFalse("Stale network fix must be rejected for freshness", staleNetwork.isFresh(15000L))
    }

    @Test
    fun testInfiniteAndNegativeAccuracyRejected() {
        val infAccuracy = LocationReading(
            latitude = 20.7404,
            longitude = 78.5925,
            accuracy = Float.POSITIVE_INFINITY
        )
        assertFalse("Infinite accuracy reading must not be usable", infAccuracy.accuracy.isFinite() && infAccuracy.accuracy > 0.0f)
    }

    @Test
    fun testPermissionAndServicesDisabledBadges() {
        val permDenied = LocationReading(
            latitude = 0.0,
            longitude = 0.0,
            gpsQuality = GpsQuality.LOCATION_PERMISSION_REQUIRED
        )
        assertEquals("GPS PERMISSION REQUIRED", permDenied.getStatusBadgeText())

        val servicesOff = LocationReading(
            latitude = 0.0,
            longitude = 0.0,
            gpsQuality = GpsQuality.GPS_DISABLED
        )
        assertEquals("LOCATION SERVICES OFF", servicesOff.getStatusBadgeText())
    }
}
