package com.safevision.ai.data.repository

import android.util.Log
import com.safevision.ai.data.api.ApiClient
import com.safevision.ai.data.model.*
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.MultipartBody
import okhttp3.RequestBody.Companion.asRequestBody
import java.io.File

class LocationRepository {
    companion object {
        private const val TAG = "SafeVision_Location"
    }

    suspend fun reverseGeocode(latitude: Double, longitude: Double): Result<ReverseGeocodeResponse> =
        withContext(Dispatchers.IO) {
            try {
                Log.d(TAG, "LOCATION_GEOCODE_REQUEST: lat=$latitude, lng=$longitude")
                val response = ApiClient.service.reverseGeocode(latitude, longitude)
                if (response.isSuccessful && response.body() != null) {
                    val body = response.body()!!
                    Log.d(TAG, "LOCATION_GEOCODE_RESULT: address=${body.formattedAddress}")
                    Result.success(body)
                } else {
                    val err = response.errorBody()?.string() ?: response.message()
                    Log.w(TAG, "LOCATION_GEOCODE_FAILED: code=${response.code()}, error=$err")
                    Result.failure(Exception("Reverse geocode failed HTTP ${response.code()}: $err"))
                }
            } catch (e: Exception) {
                Log.w(TAG, "LOCATION_GEOCODE_EXCEPTION: ${e.message}")
                Result.failure(e)
            }
        }
}

class NavigationRepository {
    companion object {
        private const val TAG = "SafeVision_NAV"
    }

    suspend fun searchAndRankRoutes(
        originLat: Double,
        originLng: Double,
        destination: String,
        travelMode: String = "walking"
    ): Result<RouteSearchResponse> = withContext(Dispatchers.IO) {
        try {
            val backendUrl = ApiClient.getBaseUrl()
            val requestUrl = "${backendUrl}navigation/routes"
            Log.i("NAVIGATION_ROUTES_REQUEST", "POST $requestUrl - origin=($originLat, $originLng), dest='$destination', mode='$travelMode', runtimeBaseUrl='$backendUrl'")
            val request = RouteSearchRequest(
                origin = LatLngPoint(originLat, originLng),
                destination = destination,
                travelMode = travelMode
            )
            val response = ApiClient.service.searchRoutes(request)

            if (response.isSuccessful && response.body() != null) {
                val body = response.body()!!
                Log.i(
                    "ROUTE_DESERIALIZED",
                    "destination='${body.destinationAddress}', routes_count=${body.routes.size}, recommended_id=${body.recommendedRouteId}"
                )
                for (r in body.routes) {
                    val firstStep = r.steps.firstOrNull()
                    val lastStep = r.steps.lastOrNull()
                    Log.i(
                        "ROUTE_DETAIL",
                        "route_id=${r.routeId}, summary='${r.summary}', dist_meters=${r.distanceMeters}, dist_text='${r.distanceText}', duration_sec=${r.durationSeconds}, duration_text='${r.durationText}', steps_count=${r.steps.size}, start=(${firstStep?.startLatitude}, ${firstStep?.startLongitude}), end=(${lastStep?.endLatitude}, ${lastStep?.endLongitude})"
                    )
                }
                Result.success(body)
            } else {
                val errorBody = response.errorBody()?.string() ?: response.message()
                Log.e(TAG, "NAV_ERROR: HTTP ${response.code()} from '$requestUrl': $errorBody")
                Result.failure(Exception("Route search failed HTTP ${response.code()}: $errorBody"))
            }
        } catch (e: Exception) {
            Log.e(TAG, "NAV_EXCEPTION: Failed connecting to '${ApiClient.getBaseUrl()}': ${e.message}", e)
            Result.failure(e)
        }
    }

    suspend fun startNavigationSession(
        routeId: Int? = null,
        destination: String? = null
    ): Result<NavigationUpdateResponse> = withContext(Dispatchers.IO) {
        try {
            val request = NavigationStartRequest(routeId = routeId, destinationAddress = destination)
            val response = ApiClient.service.startNavigation(request)
            if (response.isSuccessful && response.body() != null) {
                val update = response.body()!!
                Log.i("NAVIGATION_START_RESPONSE", "HTTP ${response.code()} OK - event=${update.event}, step=${update.stepIndex + 1}/${update.totalSteps}")
                Result.success(update)
            } else {
                val err = response.errorBody()?.string() ?: response.message()
                Log.e(TAG, "NAV_START_SESSION_ERROR: HTTP ${response.code()}: $err")
                Result.failure(Exception("Start navigation failed HTTP ${response.code()}: $err"))
            }
        } catch (e: Exception) {
            Log.e(TAG, "NAV_START_SESSION_EXCEPTION: ${e.message}", e)
            Result.failure(e)
        }
    }

    suspend fun updateLocation(
        latitude: Double,
        longitude: Double
    ): Result<NavigationUpdateResponse> = withContext(Dispatchers.IO) {
        try {
            val request = NavigationUpdateRequest(latitude = latitude, longitude = longitude)
            val response = ApiClient.service.updateNavigationLocation(request)
            if (response.isSuccessful && response.body() != null) {
                val update = response.body()!!
                Result.success(update)
            } else {
                val err = response.errorBody()?.string() ?: response.message()
                Log.w(TAG, "NAV_UPDATE_LOCATION_ERROR: HTTP ${response.code()}: $err")
                Result.failure(Exception("Location update failed HTTP ${response.code()}: $err"))
            }
        } catch (e: Exception) {
            Log.w(TAG, "NAV_UPDATE_LOCATION_NETWORK_UNAVAILABLE: ${e.message}")
            Result.failure(e)
        }
    }

    suspend fun reroute(
        latitude: Double,
        longitude: Double
    ): Result<RouteSearchResponse> = withContext(Dispatchers.IO) {
        try {
            val request = RerouteRequest(latitude = latitude, longitude = longitude)
            val response = ApiClient.service.rerouteNavigation(request)
            if (response.isSuccessful && response.body() != null) {
                val body = response.body()!!
                Log.i(TAG, "NAV_REROUTE_SUCCESS: new routes count=${body.routes.size}, recommended_id=${body.recommendedRouteId}")
                Result.success(body)
            } else {
                val err = response.errorBody()?.string() ?: response.message()
                Log.e(TAG, "NAV_REROUTE_ERROR: HTTP ${response.code()}: $err")
                Result.failure(Exception("Reroute failed HTTP ${response.code()}: $err"))
            }
        } catch (e: Exception) {
            Log.e(TAG, "NAV_REROUTE_EXCEPTION: ${e.message}", e)
            Result.failure(e)
        }
    }

    suspend fun stopNavigationSession(): Result<Unit> = withContext(Dispatchers.IO) {
        try {
            val response = ApiClient.service.stopNavigation()
            Log.d(TAG, "NAV_STOP_RESPONSE: code=${response.code()}")
            Result.success(Unit)
        } catch (e: Exception) {
            Log.w(TAG, "NAV_STOP_EXCEPTION: ${e.message}")
            Result.failure(e)
        }
    }

    suspend fun resetNavigation(): Result<Unit> = withContext(Dispatchers.IO) {
        try {
            val response = ApiClient.service.resetNavigation()
            Log.d(TAG, "NAV_RESET_RESPONSE: code=${response.code()}")
            Result.success(Unit)
        } catch (e: Exception) {
            Log.w(TAG, "NAV_RESET_EXCEPTION: ${e.message}")
            Result.failure(e)
        }
    }
}


class EmergencyRepository {
    companion object {
        private const val TAG = "SafeVision_Emergency"
    }

    suspend fun activateEmergency(): Result<EmergencyStatusResponse> = withContext(Dispatchers.IO) {
        try {
            Log.d(TAG, "EMERGENCY_TRIGGERED: Calling backend emergency/activate")
            val response = ApiClient.service.activateEmergency()
            if (response.isSuccessful && response.body() != null) {
                Result.success(response.body()!!)
            } else {
                Result.failure(Exception("Emergency activation failed: ${response.code()}"))
            }
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun confirmEmergency(
        latitude: Double?,
        longitude: Double?,
        address: String?,
        contactName: String?,
        contactNumber: String?,
        userName: String? = null,
        userId: String? = null,
        eventId: String? = null
    ): Result<EmergencyStatusResponse> = withContext(Dispatchers.IO) {
        try {
            val cleanNumber = contactNumber?.trim()
            val maskedNumber = if (cleanNumber != null && cleanNumber.length > 4) {
                "******" + cleanNumber.takeLast(4)
            } else {
                "****"
            }
            Log.d(TAG, "EMERGENCY_CONFIRMED: sender='$userName', lat=$latitude, lng=$longitude, address='$address', contact='$contactName', phone=$maskedNumber")
            val request = EmergencyConfirmRequest(
                eventId = eventId,
                userId = userId,
                userName = userName,
                latitude = latitude,
                longitude = longitude,
                address = address,
                contactName = contactName,
                contactNumber = contactNumber
            )
            val response = ApiClient.service.confirmEmergency(request)
            if (response.isSuccessful && response.body() != null) {
                Log.d(TAG, "EMERGENCY_DISPATCHED_SUCCESS: ${response.body()?.message}")
                Result.success(response.body()!!)
            } else {
                val errBody = response.errorBody()?.string() ?: response.message()
                Log.w(TAG, "EMERGENCY_CONFIRM_FAILED: HTTP ${response.code()}: $errBody")
                Result.failure(Exception("Emergency confirm failed HTTP ${response.code()}: $errBody"))
            }
        } catch (e: Exception) {
            Log.w(TAG, "EMERGENCY_CONFIRM_EXCEPTION: ${e.message}")
            Result.failure(e)
        }
    }

    suspend fun cancelEmergency(): Result<EmergencyStatusResponse> = withContext(Dispatchers.IO) {
        try {
            Log.d(TAG, "EMERGENCY_CANCELLED: Calling backend emergency/cancel")
            val response = ApiClient.service.cancelEmergency()
            if (response.isSuccessful && response.body() != null) {
                Result.success(response.body()!!)
            } else {
                Result.failure(Exception("Emergency cancel failed: ${response.code()}"))
            }
        } catch (e: Exception) {
            Result.failure(e)
        }
    }
}

class UserAccountRepository(private val context: android.content.Context) {
    companion object {
        private const val TAG = "SafeVision_User"
        private const val PREFS_NAME = "safevision_user_account_prefs"
        private const val KEY_USER_ID = "user_id"
        private const val KEY_FULL_NAME = "full_name"
        private const val KEY_PHONE = "phone_number"
        private const val KEY_EMAIL = "email"
        private const val KEY_NOTES = "emergency_notes"
        private const val KEY_LANGUAGE = "preferred_language"
    }

    private val prefs = context.getSharedPreferences(PREFS_NAME, android.content.Context.MODE_PRIVATE)

    /**
     * Loads the cached user profile synchronously from local persistent storage.
     */
    fun getLocalUserProfile(): UserProfile {
        val userId = prefs.getString(KEY_USER_ID, null) ?: "user_" + java.util.UUID.randomUUID().toString().take(8).also {
            prefs.edit().putString(KEY_USER_ID, it).apply()
        }
        val fullName = prefs.getString(KEY_FULL_NAME, "") ?: ""
        val phone = prefs.getString(KEY_PHONE, null)
        val email = prefs.getString(KEY_EMAIL, null)
        val notes = prefs.getString(KEY_NOTES, null)
        val lang = prefs.getString(KEY_LANGUAGE, "en-IN") ?: "en-IN"

        return UserProfile(
            userId = userId,
            fullName = fullName,
            phoneNumber = phone,
            email = email,
            emergencyNotes = notes,
            preferredLanguage = lang
        )
    }

    /**
     * Saves user profile locally and asynchronously syncs it with the backend database.
     */
    suspend fun saveUserProfile(profile: UserProfile): Result<UserProfile> = withContext(Dispatchers.IO) {
        try {
            // 1. Save locally to SharedPreferences
            prefs.edit()
                .putString(KEY_USER_ID, profile.userId)
                .putString(KEY_FULL_NAME, profile.fullName)
                .putString(KEY_PHONE, profile.phoneNumber)
                .putString(KEY_EMAIL, profile.email)
                .putString(KEY_NOTES, profile.emergencyNotes)
                .putString(KEY_LANGUAGE, profile.preferredLanguage)
                .apply()

            Log.i(TAG, "USER_PROFILE_SAVED_LOCAL: name='${profile.fullName}', id='${profile.userId}'")

            // 2. Sync with backend database if network available
            try {
                val response = ApiClient.service.saveUserProfile(profile)
                if (response.isSuccessful && response.body() != null) {
                    val synced = response.body()!!
                    Log.i(TAG, "USER_PROFILE_SYNCED_BACKEND_DB: ${synced.fullName} (id=${synced.userId})")
                    Result.success(synced)
                } else {
                    Log.w(TAG, "USER_PROFILE_BACKEND_SYNC_DEFERRED: HTTP ${response.code()}")
                    Result.success(profile)
                }
            } catch (e: Exception) {
                Log.w(TAG, "USER_PROFILE_BACKEND_SYNC_OFFLINE: Saved locally (${e.message})")
                Result.success(profile)
            }
        } catch (e: Exception) {
            Log.e(TAG, "USER_PROFILE_SAVE_ERROR: ${e.message}", e)
            Result.failure(e)
        }
    }
}

class SceneRepository {
    companion object {
        private const val TAG = "SafeVision_Scene"
    }

    suspend fun analyzeFrame(imageFile: File, lang: String = "en"): Result<SceneAnalysisResponse> = withContext(Dispatchers.IO) {
        try {
            Log.d(TAG, "SCENE_REQUEST_STARTED: file=${imageFile.name}, size=${imageFile.length()} bytes, lang=$lang")
            val requestFile = imageFile.asRequestBody("image/jpeg".toMediaTypeOrNull())
            val body = MultipartBody.Part.createFormData("file", imageFile.name, requestFile)
            val response = ApiClient.service.analyzeScene(body, lang)
            Log.d(TAG, "SCENE_REQUEST_HTTP_STATUS: code=${response.code()}")

            if (response.isSuccessful && response.body() != null) {
                val analysis = response.body()!!
                Log.d(TAG, "SCENE_RESPONSE_RECEIVED: caption='${analysis.caption}'")
                Log.d(TAG, "SCENE_DETECTION_COUNT: ${analysis.objects.size}")
                analysis.objects.forEach { obj ->
                    Log.d(TAG, "SCENE_OBJECT: name='${obj.name}', dir='${obj.direction}', dist='${obj.distance}', hazard=${obj.hazard}")
                }
                Log.d(TAG, "SCENE_DESCRIPTION: final='${analysis.finalDescription}', warnings=${analysis.warnings}")
                Result.success(analysis)
            } else {
                val errBody = response.errorBody()?.string() ?: response.message()
                Log.e(TAG, "SCENE_ERROR: HTTP ${response.code()}: $errBody")
                Result.failure(Exception("Scene analysis failed HTTP ${response.code()}: $errBody"))
            }
        } catch (e: Exception) {
            Log.e(TAG, "SCENE_EXCEPTION: ${e.message}")
            Result.failure(e)
        }
    }
}
