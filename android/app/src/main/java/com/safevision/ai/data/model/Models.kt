package com.safevision.ai.data.model

import com.google.gson.annotations.SerializedName

// --- Location Models ---
enum class LocationSourceType(val displayName: String) {
    GNSS("GNSS"),
    NETWORK("NETWORK"),
    CELL("CELL"),
    FUSED("FUSED"),
    UNKNOWN("UNKNOWN")
}

enum class LocationProviderType {
    REAL_GPS,
    APPROXIMATE_NETWORK,
    PERMISSION_DENIED,
    UNAVAILABLE
}

enum class GpsQuality {
    GPS_EXCELLENT,
    GPS_GOOD,
    GPS_MODERATE,
    GPS_WEAK,
    GPS_READY,
    WAITING_FOR_GPS,
    LOCATION_PERMISSION_REQUIRED,
    GPS_DISABLED;

    val isUsable: Boolean
        get() = this == GPS_EXCELLENT || this == GPS_GOOD || this == GPS_MODERATE || this == GPS_WEAK || this == GPS_READY
}

enum class GpsReadinessState {
    GPS_UNAVAILABLE,
    GPS_ACQUIRING,
    GPS_WEAK,
    GPS_READY
}

data class LocationReading(
    val latitude: Double,
    val longitude: Double,
    val accuracy: Float = 0.0f,
    val speed: Float = 0.0f,
    val bearing: Float = 0.0f,
    val altitude: Double = 0.0,
    val provider: String? = null,
    val providerType: LocationProviderType = LocationProviderType.UNAVAILABLE,
    val sourceType: LocationSourceType = LocationSourceType.UNKNOWN,
    val gpsQuality: GpsQuality = GpsQuality.WAITING_FOR_GPS,
    val gpsReadiness: GpsReadinessState = GpsReadinessState.GPS_ACQUIRING,
    val isMock: Boolean = false,
    val isGnssLocked: Boolean = false,
    val satellitesInView: Int = 0,
    val satellitesUsedInFix: Int = 0,
    val address: String? = null,
    val street: String? = null,
    val locality: String? = null,
    val city: String? = null,
    val state: String? = null,
    val country: String? = null,
    val timestamp: Long = System.currentTimeMillis(),
    val elapsedRealtimeAgeMs: Long = 0L
) {
    fun isValidCoordinates(): Boolean =
        latitude != 0.0 && longitude != 0.0 && !latitude.isNaN() && !longitude.isNaN() &&
        latitude >= -90.0 && latitude <= 90.0 && longitude >= -180.0 && longitude <= 180.0

    fun isFresh(maxAgeMs: Long = 15000L): Boolean =
        (System.currentTimeMillis() - timestamp) <= maxAgeMs

    fun isUsableForRouting(): Boolean =
        isValidCoordinates() && (gpsReadiness == GpsReadinessState.GPS_READY || gpsReadiness == GpsReadinessState.GPS_WEAK || accuracy <= 150.0f)

    fun getAccuracyLabel(): String {
        if (!isValidCoordinates()) {
            return when (gpsQuality) {
                GpsQuality.LOCATION_PERMISSION_REQUIRED -> "GPS PERMISSION REQUIRED"
                GpsQuality.GPS_DISABLED -> "LOCATION SERVICES OFF"
                else -> "GPS SEARCHING"
            }
        }
        return when {
            accuracy <= 25.0f -> "GPS EXCELLENT (±${accuracy.toInt()}m)"
            accuracy <= 50.0f -> "GPS GOOD (±${accuracy.toInt()}m)"
            accuracy <= 100.0f -> "GPS MODERATE (±${accuracy.toInt()}m)"
            else -> "GPS WEAK (±${accuracy.toInt()}m)"
        }
    }

    fun getStatusBadgeText(): String {
        if (!isValidCoordinates()) {
            return when (gpsQuality) {
                GpsQuality.LOCATION_PERMISSION_REQUIRED -> "GPS PERMISSION REQUIRED"
                GpsQuality.GPS_DISABLED -> "LOCATION SERVICES OFF"
                else -> "SEARCHING GPS..."
            }
        }
        val sourceLabel = when (sourceType) {
            LocationSourceType.GNSS -> "GNSS"
            LocationSourceType.NETWORK -> "NETWORK"
            LocationSourceType.CELL -> "CELL"
            LocationSourceType.FUSED -> "FUSED"
            LocationSourceType.UNKNOWN -> if (providerType == LocationProviderType.REAL_GPS) "GNSS" else "NETWORK"
        }
        val accMeters = accuracy.toInt()
        return when {
            accuracy <= 25.0f -> "GPS EXCELLENT • $sourceLabel • ±${accMeters}m"
            accuracy <= 50.0f -> "GPS GOOD • $sourceLabel • ±${accMeters}m"
            accuracy <= 100.0f -> "GPS MODERATE • $sourceLabel • ±${accMeters}m"
            else -> "GPS WEAK • $sourceLabel • ±${accMeters}m"
        }
    }
}

data class HealthResponse(
    @SerializedName("status") val status: String = "ok",
    @SerializedName("service") val service: String = "SafeVision AI",
    @SerializedName("version") val version: String = "1.0.0",
    @SerializedName("environment") val environment: String = "production"
)

data class ReadyResponse(
    @SerializedName("status") val status: String = "ready",
    @SerializedName("service") val service: String = "SafeVision AI",
    @SerializedName("version") val version: String = "1.0.0",
    @SerializedName("ready") val ready: Boolean = true,
    @SerializedName("dependencies") val dependencies: Map<String, Any> = emptyMap()
)

data class ReverseGeocodeResponse(
    @SerializedName("formatted_address") val formattedAddress: String? = null,
    @SerializedName("address") val address: String? = null,
    @SerializedName("display_name") val displayName: String? = null,
    @SerializedName("street") val street: String? = null,
    @SerializedName("locality") val locality: String? = null,
    @SerializedName("city") val city: String? = null,
    @SerializedName("state") val state: String? = null,
    @SerializedName("country") val country: String? = null,
    @SerializedName("latitude") val latitude: Double? = null,
    @SerializedName("longitude") val longitude: Double? = null
)


// --- Navigation & Route Models ---
data class LatLngPoint(
    @SerializedName("latitude") val latitude: Double,
    @SerializedName("longitude") val longitude: Double
)

data class RouteStep(
    @SerializedName("instruction") val instruction: String,
    @SerializedName("distance_meters") val distanceMeters: Int,
    @SerializedName("duration_seconds") val durationSeconds: Int,
    @SerializedName("maneuver") val maneuver: String? = null,
    @SerializedName("start_latitude") val startLatitude: Double,
    @SerializedName("start_longitude") val startLongitude: Double,
    @SerializedName("end_latitude") val endLatitude: Double,
    @SerializedName("end_longitude") val endLongitude: Double,
    @SerializedName("polyline") val polyline: String? = null
)

data class Route(
    @SerializedName("route_id") val routeId: Int,
    @SerializedName("summary") val summary: String,
    @SerializedName("distance") val distanceText: String,
    @SerializedName("duration") val durationText: String,
    @SerializedName("distance_meters") val distanceMeters: Int,
    @SerializedName("duration_seconds") val durationSeconds: Int,
    @SerializedName("accessibility_score") val accessibilityScore: Int,
    @SerializedName("features") val features: Map<String, Any> = emptyMap(),
    @SerializedName("recommended") val isRecommended: Boolean = false,
    @SerializedName("steps") val steps: List<RouteStep> = emptyList()
)

data class RouteSearchRequest(
    @SerializedName("origin") val origin: LatLngPoint,
    @SerializedName("destination") val destination: String,
    @SerializedName("travel_mode") val travelMode: String = "walking"
)

data class RouteSearchResponse(
    @SerializedName("origin_address") val originAddress: String?,
    @SerializedName("destination_address") val destinationAddress: String,
    @SerializedName("routes") val routes: List<Route>,
    @SerializedName("recommended_route_id") val recommendedRouteId: Int?,
    @SerializedName("recommendation_message") val recommendationMessage: String
)

enum class NavigationState {
    IDLE,
    CALCULATING_ROUTES,
    NAVIGATING,
    ARRIVED,
    OFF_ROUTE,
    ERROR
}

enum class GuidanceEventType {
    INITIAL,
    APPROACH_WARNING,
    TURN_NOW,
    ON_TRACK,
    OFF_ROUTE,
    ARRIVED
}

data class NavigationGuidance(
    val eventType: GuidanceEventType,
    val instruction: String,
    val distanceToNextStep: Double,
    val remainingDistanceMeters: Double = 0.0,
    val currentStepIndex: Int,
    val totalSteps: Int,
    val destinationName: String
)

data class NavigationStartRequest(
    @SerializedName("route_id") val routeId: Int? = null,
    @SerializedName("destination_address") val destinationAddress: String? = null
)

data class NavigationUpdateRequest(
    @SerializedName("latitude") val latitude: Double,
    @SerializedName("longitude") val longitude: Double
)

data class NavigationUpdateResponse(
    @SerializedName("event") val event: String,
    @SerializedName("step_index") val stepIndex: Int,
    @SerializedName("total_steps") val totalSteps: Int,
    @SerializedName("instruction") val instruction: String,
    @SerializedName("distance_to_step_end") val distanceToStepEnd: Double,
    @SerializedName("distance_remaining_total") val distanceRemainingTotal: Double,
    @SerializedName("should_announce") val shouldAnnounce: Boolean,
    @SerializedName("announcement_text") val announcementText: String,
    @SerializedName("is_arrived") val isArrived: Boolean,
    @SerializedName("is_off_route") val isOffRoute: Boolean
)

data class RerouteRequest(
    @SerializedName("latitude") val latitude: Double,
    @SerializedName("longitude") val longitude: Double
)

// --- User Account & Profile Models ---
data class UserProfile(
    @SerializedName("user_id") val userId: String = "user_default",
    @SerializedName("full_name") val fullName: String = "",
    @SerializedName("phone_number") val phoneNumber: String? = null,
    @SerializedName("email") val email: String? = null,
    @SerializedName("emergency_notes") val emergencyNotes: String? = null,
    @SerializedName("preferred_language") val preferredLanguage: String = "en-IN"
) {
    val isConfigured: Boolean
        get() = fullName.isNotBlank()
}

// --- Emergency Models ---
enum class EmergencyStatus {
    IDLE,
    CONFIRMATION_REQUIRED,
    ACTIVATED,
    CANCELLED
}

data class EmergencyContact(
    @SerializedName("name") val name: String,
    @SerializedName("phoneNumber") val phoneNumber: String
) {
    val redactedPhoneNumber: String
        get() {
            val clean = phoneNumber.trim()
            return if (clean.length <= 4) "****" else "******" + clean.takeLast(4)
        }

    val accessibleSpokenNumber: String
        get() {
            // E.g. "+91 98765" -> "plus nine one..." for clean screen reader speech
            return phoneNumber.map { ch ->
                when (ch) {
                    '+' -> "plus "
                    in '0'..'9' -> "$ch "
                    else -> ""
                }
            }.joinToString("").trim()
        }
}

data class EmergencyConfirmRequest(
    @SerializedName("event_id") val eventId: String? = null,
    @SerializedName("user_id") val userId: String? = null,
    @SerializedName("user_name") val userName: String? = null,
    @SerializedName("latitude") val latitude: Double? = null,
    @SerializedName("longitude") val longitude: Double? = null,
    @SerializedName("address") val address: String? = null,
    @SerializedName("contact_name") val contactName: String? = null,
    @SerializedName("contact_number") val contactNumber: String? = null
)

data class EmergencyStatusResponse(
    @SerializedName("event_id") val eventId: String? = null,
    @SerializedName("status") val status: String,
    @SerializedName("requires_confirmation") val requiresConfirmation: Boolean? = null,
    @SerializedName("message") val message: String? = null,
    @SerializedName("user_name") val userName: String? = null,
    @SerializedName("contact_name") val contactName: String? = null,
    @SerializedName("contact_number") val contactNumber: String? = null
)

// --- Scene Understanding Models ---
data class DetectedObject(
    @SerializedName("name") val name: String,
    @SerializedName("direction") val direction: String,
    @SerializedName("distance") val distance: String,
    @SerializedName("hazard") val hazard: Boolean,
    @SerializedName("center_x") val centerX: Float? = null,
    @SerializedName("center_y") val centerY: Float? = null
)

data class SceneAnalysisResponse(
    @SerializedName("caption") val caption: String,
    @SerializedName("objects") val objects: List<DetectedObject> = emptyList(),
    @SerializedName("warnings") val warnings: List<String> = emptyList(),
    @SerializedName("final_description") val finalDescription: String
)

// --- Language Model ---
enum class AppLanguage(val code: String, val displayName: String) {
    ENGLISH("en-IN", "English"),
    HINDI("hi-IN", "हिंदी"),
    MARATHI("mr-IN", "मराठी")
}
