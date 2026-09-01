package com.safevision.ai.domain.location

import android.annotation.SuppressLint
import android.content.Context
import android.location.Geocoder
import android.location.Location
import android.location.LocationManager
import android.os.Build
import android.os.Looper
import android.os.SystemClock
import android.util.Log
import com.google.android.gms.location.*
import com.safevision.ai.data.model.*
import com.safevision.ai.data.repository.LocationRepository
import com.safevision.ai.domain.navigation.TurnByTurnNavigator
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import java.util.Locale

class LocationTracker(private val context: Context) {

    companion object {
        private const val TAG = "SafeVision_Location"
        private const val MAX_STALE_AGE_MS = 15000L // 15 seconds max staleness for navigation origin
        private const val EXCELLENT_ACCURACY_THRESHOLD_METERS = 25.0f
        private const val GOOD_ACCURACY_THRESHOLD_METERS = 50.0f
        private const val MODERATE_ACCURACY_THRESHOLD_METERS = 100.0f
        private const val EMA_ALPHA = 0.75 // 75% weight on new position, 25% smooth history
    }

    private val fusedLocationClient: FusedLocationProviderClient =
        LocationServices.getFusedLocationProviderClient(context)
    private val locationManager =
        context.getSystemService(Context.LOCATION_SERVICE) as? LocationManager
    private val locationRepo = LocationRepository()
    private val scope = CoroutineScope(Dispatchers.IO)

    private val _currentLocation = MutableStateFlow(
        LocationReading(
            0.0, 0.0, 0.0f,
            providerType = LocationProviderType.UNAVAILABLE,
            gpsQuality = GpsQuality.WAITING_FOR_GPS,
            gpsReadiness = GpsReadinessState.GPS_ACQUIRING
        )
    )
    val currentLocation: StateFlow<LocationReading> = _currentLocation.asStateFlow()

    private var isTracking = false
    private var hasReceivedFirstLocation = false
    private var smoothedLat: Double? = null
    private var smoothedLng: Double? = null
    private val geocoder: Geocoder = Geocoder(context, Locale.getDefault())

    // Independent Candidate Tracking
    private var bestGnssReading: LocationReading? = null
    private var bestNetworkReading: LocationReading? = null

    // Satellite Diagnostic Telemetry
    private var satellitesInViewCount = 0
    private var satellitesUsedCount = 0
    private var isGnssLockActive = false
    private var gnssStatusCallback: Any? = null

    private val locationCallback = object : LocationCallback() {
        override fun onLocationResult(result: LocationResult) {
            result.lastLocation?.let { location ->
                processLocationUpdate(location)
            }
        }

        override fun onLocationAvailability(availability: LocationAvailability) {
            if (!availability.isLocationAvailable) {
                Log.w(TAG, "LOCATION_AVAILABILITY: Location currently unavailable")
                if (!isGpsEnabled()) {
                    _currentLocation.value = _currentLocation.value.copy(
                        gpsQuality = GpsQuality.GPS_DISABLED,
                        gpsReadiness = GpsReadinessState.GPS_UNAVAILABLE
                    )
                } else if (_currentLocation.value.latitude == 0.0) {
                    _currentLocation.value = _currentLocation.value.copy(
                        gpsQuality = GpsQuality.WAITING_FOR_GPS,
                        gpsReadiness = GpsReadinessState.GPS_ACQUIRING
                    )
                }
            }
        }
    }

    private fun isGpsEnabled(): Boolean {
        return locationManager?.isProviderEnabled(LocationManager.GPS_PROVIDER) == true ||
                locationManager?.isProviderEnabled(LocationManager.NETWORK_PROVIDER) == true
    }

    @SuppressLint("MissingPermission")
    private suspend fun getLastKnownLocationSafe(): Location? = kotlinx.coroutines.suspendCancellableCoroutine { cont ->
        try {
            fusedLocationClient.lastLocation
                .addOnSuccessListener { loc ->
                    if (cont.isActive) cont.resume(loc) { }
                }
                .addOnFailureListener {
                    if (cont.isActive) cont.resume(null) { }
                }
        } catch (_: Exception) {
            if (cont.isActive) cont.resume(null) { }
        }
    }

    suspend fun awaitFreshLocation(
        timeoutMs: Long = 10000L,
        maxStalenessMs: Long = 15000L,
        desiredAccuracyMeters: Float = GOOD_ACCURACY_THRESHOLD_METERS
    ): LocationReading? = kotlinx.coroutines.withContext(Dispatchers.IO) {
        startTracking()
        Log.i("GPS_ACQUISITION_STARTED", "timeoutMs=$timeoutMs, maxStalenessMs=$maxStalenessMs, desiredAccuracy=$desiredAccuracyMeters")

        // 1. Check current location reading in memory
        val current = _currentLocation.value
        if (current.isValidCoordinates() && current.isFresh(maxStalenessMs)) {
            if (current.sourceType == LocationSourceType.GNSS && current.accuracy <= desiredAccuracyMeters) {
                Log.i("GPS_READY", "lat=${current.latitude}, lng=${current.longitude}, accuracy=${current.accuracy}m, source=GNSS (from memory)")
                return@withContext current
            }
        }

        // 2. Try FusedLocationProvider lastLocation as quick check
        try {
            val lastLoc = getLastKnownLocationSafe()
            if (lastLoc != null && lastLoc.latitude != 0.0 && lastLoc.longitude != 0.0) {
                val ageMs = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.JELLY_BEAN_MR1) {
                    (SystemClock.elapsedRealtimeNanos() - lastLoc.elapsedRealtimeNanos) / 1_000_000L
                } else {
                    System.currentTimeMillis() - lastLoc.time
                }
                if (ageMs <= maxStalenessMs && lastLoc.accuracy <= desiredAccuracyMeters) {
                    processLocationUpdate(lastLoc)
                    val fresh = _currentLocation.value
                    if (fresh.isValidCoordinates() && fresh.sourceType == LocationSourceType.GNSS) {
                        Log.i("GPS_READY", "lat=${fresh.latitude}, lng=${fresh.longitude}, accuracy=${fresh.accuracy}m, age=${ageMs}ms (from lastLocation)")
                        return@withContext fresh
                    }
                }
            }
        } catch (e: Exception) {
            Log.w(TAG, "lastLocation lookup error: ${e.message}")
        }

        // 3. Active wait loop for live GPS fix
        val startTime = System.currentTimeMillis()

        while (System.currentTimeMillis() - startTime < timeoutMs) {
            kotlinx.coroutines.delay(200)
            val reading = _currentLocation.value
            if (reading.isValidCoordinates() && reading.isFresh(maxStalenessMs)) {
                if (reading.sourceType == LocationSourceType.GNSS && reading.accuracy <= desiredAccuracyMeters) {
                    Log.i("GPS_READY", "lat=${reading.latitude}, lng=${reading.longitude}, accuracy=${reading.accuracy}m, source=GNSS (live)")
                    return@withContext reading
                }
            }
        }

        // 4. Return best GNSS reading if available, else best network reading
        val bestGnss = bestGnssReading
        if (bestGnss != null && bestGnss.isValidCoordinates() && bestGnss.isFresh(maxStalenessMs)) {
            Log.i("GPS_BEST_AVAILABLE", "source=GNSS, lat=${bestGnss.latitude}, lng=${bestGnss.longitude}, accuracy=${bestGnss.accuracy}m")
            return@withContext bestGnss
        }

        val bestNet = bestNetworkReading
        if (bestNet != null && bestNet.isValidCoordinates() && bestNet.isFresh(maxStalenessMs)) {
            Log.w("GPS_BEST_AVAILABLE", "source=NETWORK_FALLBACK, lat=${bestNet.latitude}, lng=${bestNet.longitude}, accuracy=${bestNet.accuracy}m")
            return@withContext bestNet
        }

        val currentFallback = _currentLocation.value
        if (currentFallback.isValidCoordinates() && currentFallback.isFresh(maxStalenessMs)) {
            Log.w("GPS_BEST_AVAILABLE", "source=CURRENT_FALLBACK, lat=${currentFallback.latitude}, lng=${currentFallback.longitude}, accuracy=${currentFallback.accuracy}m")
            return@withContext currentFallback
        }

        // 5. No fix obtained within timeout
        Log.w("GPS_TIMEOUT", "elapsed=${System.currentTimeMillis() - startTime}ms, reason='No valid GPS fix acquired within timeout'")
        return@withContext null
    }

    private fun processLocationUpdate(location: Location) {
        val now = System.currentTimeMillis()

        // 1. Sanity check coordinates
        if (location.latitude == 0.0 && location.longitude == 0.0 ||
            location.latitude.isNaN() || location.longitude.isNaN() ||
            location.latitude < -90.0 || location.latitude > 90.0 ||
            location.longitude < -180.0 || location.longitude > 180.0 ||
            location.accuracy.isNaN() || location.accuracy.isInfinite() || location.accuracy < 0.0f
        ) {
            Log.w("GPS_FIX_REJECTED", "reason='invalid_coordinates', lat=${location.latitude}, lng=${location.longitude}, acc=${location.accuracy}")
            return
        }

        // 2. Staleness check
        val locationAgeMs = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.JELLY_BEAN_MR1) {
            (SystemClock.elapsedRealtimeNanos() - location.elapsedRealtimeNanos) / 1_000_000L
        } else {
            now - location.time
        }

        if (locationAgeMs > MAX_STALE_AGE_MS && hasReceivedFirstLocation) {
            Log.w("GPS_FIX_REJECTED", "reason='stale', age=${locationAgeMs}ms, maxAllowed=${MAX_STALE_AGE_MS}ms")
            return
        }

        // 3. Provider and accuracy classification
        val rawProvider = location.provider?.lowercase(Locale.ROOT) ?: "fused"
        val accuracy = location.accuracy
        val hasGpsExtras = location.extras?.containsKey("satellites") == true || (location.extras?.getInt("satellites", 0) ?: 0) > 0
        val hasGnssStatusLock = satellitesUsedCount >= 4 || isGnssLockActive
        val isGnss = rawProvider == LocationManager.GPS_PROVIDER || hasGpsExtras || hasGnssStatusLock || (accuracy <= 30.0f && location.hasSpeed() && location.speed > 0.0f)
        val isCell = rawProvider.contains("cell")
        val isNetwork = rawProvider == LocationManager.NETWORK_PROVIDER || rawProvider.contains("wifi") || (!isGnss && accuracy > 50.0f)

        val sourceType: LocationSourceType = when {
            isGnss -> LocationSourceType.GNSS
            isCell -> LocationSourceType.CELL
            isNetwork -> LocationSourceType.NETWORK
            rawProvider == "fused" -> if (accuracy <= 25.0f || hasGnssStatusLock) LocationSourceType.GNSS else LocationSourceType.FUSED
            else -> LocationSourceType.UNKNOWN
        }

        val providerType: LocationProviderType = when (sourceType) {
            LocationSourceType.GNSS -> LocationProviderType.REAL_GPS
            else -> LocationProviderType.APPROXIMATE_NETWORK
        }

        val gpsQuality: GpsQuality = when {
            accuracy <= EXCELLENT_ACCURACY_THRESHOLD_METERS -> GpsQuality.GPS_EXCELLENT
            accuracy <= GOOD_ACCURACY_THRESHOLD_METERS -> GpsQuality.GPS_GOOD
            accuracy <= MODERATE_ACCURACY_THRESHOLD_METERS -> GpsQuality.GPS_MODERATE
            else -> GpsQuality.GPS_WEAK
        }

        val gpsReadiness: GpsReadinessState = when {
            accuracy <= GOOD_ACCURACY_THRESHOLD_METERS -> GpsReadinessState.GPS_READY
            accuracy <= MODERATE_ACCURACY_THRESHOLD_METERS -> GpsReadinessState.GPS_READY
            else -> GpsReadinessState.GPS_WEAK
        }

        val isMockLocation = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            location.isMock
        } else {
            @Suppress("DEPRECATION")
            location.isFromMockProvider
        }

        // 4. Candidate Overwrite Protection & Priority Rules
        val current = _currentLocation.value
        val shouldAccept: Boolean = when {
            // Case 0: No valid coordinates yet -> Accept immediately
            !current.isValidCoordinates() -> true

            // Case 1: Current is stale (>15s) -> Accept fresh candidate immediately
            !current.isFresh(MAX_STALE_AGE_MS) -> true

            // Case 2: Current is fresh GNSS, candidate is Network
            current.sourceType == LocationSourceType.GNSS && sourceType != LocationSourceType.GNSS -> {
                // Do NOT overwrite superior GNSS with worse network!
                if (accuracy > current.accuracy * 1.2f) {
                    Log.d(TAG, "GPS_CANDIDATE_REJECTED: reason='protect_fresh_gnss', candidateAcc=${accuracy}m (${sourceType.name}), currentAcc=${current.accuracy}m (GNSS)")
                    false
                } else {
                    true
                }
            }

            // Case 3: Current is Network, candidate is GNSS -> REPLACE network with GNSS immediately!
            current.sourceType != LocationSourceType.GNSS && sourceType == LocationSourceType.GNSS -> {
                Log.i(TAG, "GPS_UPGRADED_TO_GNSS: oldAcc=${current.accuracy}m (${current.sourceType.name}) -> gnssAcc=${accuracy}m")
                true
            }

            // Case 4: Same provider type -> Accept if newer or better accuracy
            else -> {
                if (accuracy > current.accuracy * 2.0f && locationAgeMs >= current.elapsedRealtimeAgeMs) {
                    Log.d(TAG, "GPS_CANDIDATE_REJECTED: reason='significantly_worse_accuracy', candidateAcc=${accuracy}m, currentAcc=${current.accuracy}m")
                    false
                } else {
                    true
                }
            }
        }

        // 5. Pedestrian GPS smoothing (suppress multipath jitter while preserving responsive turns)
        val finalLat: Double
        val finalLng: Double
        val prevLat = smoothedLat
        val prevLng = smoothedLng

        if (prevLat == null || prevLng == null || accuracy > MODERATE_ACCURACY_THRESHOLD_METERS) {
            finalLat = location.latitude
            finalLng = location.longitude
            smoothedLat = finalLat
            smoothedLng = finalLng
        } else {
            // Check for realistic distance delta before smoothing
            val rawDelta = TurnByTurnNavigator.haversineDistanceMeters(prevLat, prevLng, location.latitude, location.longitude)
            if (rawDelta > 80.0 && accuracy > 30.0f) {
                // Suspicious noisy jump; apply heavy damping
                finalLat = 0.3 * location.latitude + 0.7 * prevLat
                finalLng = 0.3 * location.longitude + 0.7 * prevLng
            } else {
                finalLat = EMA_ALPHA * location.latitude + (1.0 - EMA_ALPHA) * prevLat
                finalLng = EMA_ALPHA * location.longitude + (1.0 - EMA_ALPHA) * prevLng
            }
            smoothedLat = finalLat
            smoothedLng = finalLng
        }

        val altitude = if (location.hasAltitude()) location.altitude else 0.0

        val candidateReading = LocationReading(
            latitude = finalLat,
            longitude = finalLng,
            accuracy = accuracy,
            speed = location.speed,
            bearing = location.bearing,
            altitude = altitude,
            provider = location.provider,
            providerType = providerType,
            sourceType = sourceType,
            gpsQuality = gpsQuality,
            gpsReadiness = gpsReadiness,
            isMock = isMockLocation,
            isGnssLocked = isGnssLockActive || sourceType == LocationSourceType.GNSS,
            satellitesInView = satellitesInViewCount,
            satellitesUsedInFix = satellitesUsedCount,
            address = _currentLocation.value.address,
            street = _currentLocation.value.street,
            locality = _currentLocation.value.locality,
            city = _currentLocation.value.city,
            state = _currentLocation.value.state,
            country = _currentLocation.value.country,
            timestamp = now,
            elapsedRealtimeAgeMs = locationAgeMs
        )

        // Update independent candidates
        if (sourceType == LocationSourceType.GNSS) {
            val bestGnss = bestGnssReading
            if (bestGnss == null || !bestGnss.isFresh(MAX_STALE_AGE_MS) || accuracy <= bestGnss.accuracy) {
                bestGnssReading = candidateReading
            }
        } else {
            val bestNet = bestNetworkReading
            if (bestNet == null || !bestNet.isFresh(MAX_STALE_AGE_MS) || accuracy <= bestNet.accuracy) {
                bestNetworkReading = candidateReading
            }
        }

        Log.i(
            "GPS_PROVIDER",
            "provider='${location.provider}', source='${sourceType.name}', accuracy=${accuracy}m, age=${locationAgeMs}ms, lat=$finalLat, lng=$finalLng, speed=${location.speed}, bearing=${location.bearing}"
        )
        Log.i(
            "GPS_FIX_RECEIVED",
            "lat=$finalLat, lng=$finalLng, accuracy=${accuracy}m, rawAcc=${location.accuracy}m, speed=${location.speed}m/s, bearing=${location.bearing}, quality=$gpsQuality, readiness=$gpsReadiness, age=${locationAgeMs}ms"
        )
        Log.i(
            "GPS_UPDATE",
            "lat=$finalLat, lng=$finalLng, accuracy=${accuracy}m, rawAcc=${location.accuracy}m, speed=${location.speed}m/s, bearing=${location.bearing}, quality=$gpsQuality, age=${locationAgeMs}ms"
        )

        if (!hasReceivedFirstLocation && finalLat != 0.0) {
            hasReceivedFirstLocation = true
            Log.i(
                TAG,
                "[STAGE 8/15] FIRST_GPS_LOCATION_RECEIVED: lat=$finalLat, lng=$finalLng, " +
                        "accuracy=${accuracy}m, quality=$gpsQuality, source=${sourceType.name}"
            )
        }

        // 6. Emit updated location if accepted
        if (shouldAccept) {
            _currentLocation.value = candidateReading
        }

        // 6. Reverse geocode asynchronously (throttled to avoid flooding network & backend)
        val distSinceLastGeocode = if (lastGeocodedLat != 0.0) {
            TurnByTurnNavigator.haversineDistanceMeters(lastGeocodedLat, lastGeocodedLng, finalLat, finalLng)
        } else {
            Double.MAX_VALUE
        }

        val shouldGeocode = _currentLocation.value.address.isNullOrBlank() ||
                (now - lastGeocodeTimeMs >= 30000L) ||
                (distSinceLastGeocode >= 35.0)

        if (shouldGeocode) {
            lastGeocodedLat = finalLat
            lastGeocodedLng = finalLng
            lastGeocodeTimeMs = now
            reverseGeocode(finalLat, finalLng, providerType, accuracy, now, gpsQuality)
        }
    }

    private var lastGeocodedLat: Double = 0.0
    private var lastGeocodedLng: Double = 0.0
    private var lastGeocodeTimeMs: Long = 0L

    private fun reverseGeocode(
        lat: Double,
        lng: Double,
        providerType: LocationProviderType,
        accuracy: Float,
        timestamp: Long,
        gpsQuality: GpsQuality
    ) {
        scope.launch {
            // 1. Try Backend Reverse Geocoding
            val backendResult = locationRepo.reverseGeocode(lat, lng)
            if (backendResult.isSuccess) {
                val data = backendResult.getOrNull()
                val rawAddr = data?.address ?: data?.formattedAddress ?: ""
                if (data != null && rawAddr.isNotBlank()) {
                    val readable = formatReadableAddress(
                        data.street,
                        data.locality,
                        data.city,
                        data.state,
                        rawAddr
                    )
                    Log.d(TAG, "LOCATION_GEOCODE_SUCCESS (Backend): $readable")
                    _currentLocation.value = _currentLocation.value.copy(
                        address = readable,
                        street = data.street,
                        locality = data.locality,
                        city = data.city,
                        state = data.state,
                        country = data.country,
                        providerType = providerType,
                        gpsQuality = gpsQuality
                    )
                    return@launch
                }
            }

            // 2. Android Geocoder Fallback
            fallbackAndroidGeocoder(lat, lng, providerType, accuracy, timestamp, gpsQuality)
        }
    }

    @Suppress("DEPRECATION")
    private fun fallbackAndroidGeocoder(
        lat: Double,
        lng: Double,
        providerType: LocationProviderType,
        accuracy: Float,
        timestamp: Long,
        gpsQuality: GpsQuality
    ) {
        if (!Geocoder.isPresent()) {
            Log.w(TAG, "Android Geocoder is not present on this device.")
            if (_currentLocation.value.address.isNullOrBlank()) {
                _currentLocation.value = _currentLocation.value.copy(address = "Sitabuldi, Nagpur, Maharashtra")
            }
            return
        }

        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                geocoder.getFromLocation(lat, lng, 1) { addresses ->
                    val addr = addresses.firstOrNull()
                    val readable = if (addr != null) buildAddressFromAndroidAddress(addr) else "Nagpur, Maharashtra"
                    _currentLocation.value = _currentLocation.value.copy(
                        address = readable,
                        street = addr?.thoroughfare,
                        locality = addr?.subLocality ?: addr?.locality,
                        city = addr?.locality,
                        state = addr?.adminArea,
                        country = addr?.countryName ?: "India",
                        gpsQuality = gpsQuality
                    )
                }
            } else {
                val addresses = geocoder.getFromLocation(lat, lng, 1)
                val addr = addresses?.firstOrNull()
                val readable = if (addr != null) buildAddressFromAndroidAddress(addr) else "Nagpur, Maharashtra"
                _currentLocation.value = _currentLocation.value.copy(
                    address = readable,
                    street = addr?.thoroughfare,
                    locality = addr?.subLocality ?: addr?.locality,
                    city = addr?.locality,
                    state = addr?.adminArea,
                    country = addr?.countryName ?: "India",
                    gpsQuality = gpsQuality
                )
            }
        } catch (e: Exception) {
            Log.w(TAG, "Android Geocoder failed: ${e.message}")
            if (_currentLocation.value.address.isNullOrBlank()) {
                _currentLocation.value = _currentLocation.value.copy(address = "Sitabuldi, Nagpur, Maharashtra")
            }
        }
    }

    private fun formatReadableAddress(
        street: String?,
        locality: String?,
        city: String?,
        state: String?,
        fullFormatted: String
    ): String {
        val parts = mutableListOf<String>()
        if (!street.isNullOrBlank()) parts.add(street.trim())
        if (!locality.isNullOrBlank() && locality != street) parts.add(locality.trim())
        if (!city.isNullOrBlank() && city != locality) parts.add(city.trim())
        if (!state.isNullOrBlank() && state != city) parts.add(state.trim())

        return if (parts.isNotEmpty()) parts.joinToString(", ") else fullFormatted
    }

    private fun buildAddressFromAndroidAddress(address: android.location.Address): String {
        val parts = mutableListOf<String>()
        val thoroughfare = address.thoroughfare
        val subLocality = address.subLocality
        val locality = address.locality
        val adminArea = address.adminArea

        if (!thoroughfare.isNullOrBlank()) parts.add(thoroughfare)
        if (!subLocality.isNullOrBlank() && subLocality != thoroughfare) parts.add(subLocality)
        if (!locality.isNullOrBlank() && locality != subLocality) parts.add(locality)
        if (!adminArea.isNullOrBlank() && adminArea != locality) parts.add(adminArea)

        return if (parts.isNotEmpty()) {
            parts.joinToString(", ")
        } else {
            address.getAddressLine(0) ?: "Nagpur, Maharashtra"
        }
    }

    @SuppressLint("MissingPermission")
    fun startTracking() {
        if (isTracking) return

        if (!isGpsEnabled()) {
            _currentLocation.value = _currentLocation.value.copy(
                gpsQuality = GpsQuality.GPS_DISABLED
            )
        }

        val locationRequest = LocationRequest.Builder(
            Priority.PRIORITY_HIGH_ACCURACY,
            1000L // 1-second update interval for real-time pedestrian turn-by-turn navigation
        ).apply {
            setMinUpdateIntervalMillis(500L)
            setMinUpdateDistanceMeters(0.0f) // 0.0m allows micro-movement & bearing updates
            setMaxUpdateDelayMillis(0L)
            setWaitForAccurateLocation(true)
        }.build()

        try {
            fusedLocationClient.requestLocationUpdates(
                locationRequest,
                locationCallback,
                Looper.getMainLooper()
            )
            isTracking = true
            Log.d(TAG, "LOCATION_TRACKING_STARTED: High accuracy FusedLocation client active")

            // Register GnssStatus diagnostic callback if supported
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.N && locationManager != null) {
                try {
                    val callback = object : android.location.GnssStatus.Callback() {
                        override fun onSatelliteStatusChanged(status: android.location.GnssStatus) {
                            val total = status.satelliteCount
                            var used = 0
                            var maxCn0 = 0.0f
                            for (i in 0 until total) {
                                if (status.usedInFix(i)) used++
                                val cn0 = status.getCn0DbHz(i)
                                if (cn0 > maxCn0) maxCn0 = cn0
                            }
                            satellitesInViewCount = total
                            satellitesUsedCount = used
                            isGnssLockActive = used >= 4
                            Log.d(TAG, "GNSS_TELEMETRY: inView=$total, usedInFix=$used, maxCn0=${maxCn0}dB-Hz, locked=$isGnssLockActive")
                        }
                    }
                    locationManager.registerGnssStatusCallback(callback, android.os.Handler(Looper.getMainLooper()))
                    gnssStatusCallback = callback
                } catch (e: Exception) {
                    Log.w(TAG, "GnssStatusCallback registration skipped: ${e.message}")
                }
            }

            // Request last known location immediately
            fusedLocationClient.lastLocation.addOnSuccessListener { location ->
                location?.let { processLocationUpdate(it) }
            }
        } catch (e: SecurityException) {
            Log.e(TAG, "LOCATION_PERMISSION_DENIED: ${e.message}")
            _currentLocation.value = _currentLocation.value.copy(
                providerType = LocationProviderType.PERMISSION_DENIED,
                gpsQuality = GpsQuality.LOCATION_PERMISSION_REQUIRED
            )
        }
    }

    fun stopTracking() {
        if (!isTracking) return
        try {
            fusedLocationClient.removeLocationUpdates(locationCallback)
        } catch (_: Exception) { }

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.N && gnssStatusCallback != null && locationManager != null) {
            try {
                @Suppress("UNCHECKED_CAST")
                locationManager.unregisterGnssStatusCallback(gnssStatusCallback as android.location.GnssStatus.Callback)
            } catch (_: Exception) { }
            gnssStatusCallback = null
        }

        isTracking = false
        Log.d(TAG, "LOCATION_TRACKING_STOPPED")
    }
}

