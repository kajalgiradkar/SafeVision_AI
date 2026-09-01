package com.safevision.ai.data.api

import android.content.Context
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import android.util.Log
import com.safevision.ai.core.config.AppConfig
import com.safevision.ai.data.model.*
import okhttp3.Interceptor
import okhttp3.MultipartBody
import okhttp3.OkHttpClient
import okhttp3.Response as OkHttpResponse
import okhttp3.logging.HttpLoggingInterceptor
import retrofit2.Response
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.*
import java.util.concurrent.TimeUnit

interface SafeVisionApiService {

    @GET("health")
    suspend fun checkHealth(): Response<HealthResponse>

    @GET("ready")
    suspend fun checkReadiness(): Response<ReadyResponse>

    // User Account & Profile
    @POST("user/profile")
    suspend fun saveUserProfile(@Body request: UserProfile): Response<UserProfile>

    @GET("user/profile/{user_id}")
    suspend fun getUserProfile(@Path("user_id") userId: String): Response<UserProfile>

    // Location & Reverse Geocoding
    @GET("location/reverse-geocode")
    suspend fun reverseGeocode(
        @Query("latitude") latitude: Double,
        @Query("longitude") longitude: Double
    ): Response<ReverseGeocodeResponse>

    // Navigation & Safe Path
    @POST("navigation/routes")
    suspend fun searchRoutes(@Body request: RouteSearchRequest): Response<RouteSearchResponse>

    @POST("navigation/start")
    suspend fun startNavigation(@Body request: NavigationStartRequest): Response<NavigationUpdateResponse>

    @POST("navigation/update")
    suspend fun updateNavigationLocation(@Body request: NavigationUpdateRequest): Response<NavigationUpdateResponse>

    @POST("navigation/reroute")
    suspend fun rerouteNavigation(@Body request: RerouteRequest): Response<RouteSearchResponse>

    @POST("navigation/stop")
    suspend fun stopNavigation(): Response<Map<String, Any>>

    @GET("navigation/status")
    suspend fun getNavigationStatus(): Response<Map<String, Any>>

    @POST("navigation/reset")
    suspend fun resetNavigation(): Response<Map<String, Any>>

    // Emergency SOS
    @GET("emergency/status")
    suspend fun getEmergencyStatus(): Response<EmergencyStatusResponse>

    @POST("emergency/activate")
    suspend fun activateEmergency(): Response<EmergencyStatusResponse>

    @POST("emergency/confirm")
    suspend fun confirmEmergency(@Body request: EmergencyConfirmRequest): Response<EmergencyStatusResponse>

    @POST("emergency/cancel")
    suspend fun cancelEmergency(): Response<EmergencyStatusResponse>

    // Scene Understanding
    @Multipart
    @POST("scene/analyze")
    suspend fun analyzeScene(
        @Part file: MultipartBody.Part,
        @Query("lang") lang: String = "en"
    ): Response<SceneAnalysisResponse>


    // Language
    @GET("language")
    suspend fun getLanguage(): Response<Map<String, Any>>

}

object ApiClient {
    private const val TAG = "SafeVision_Api"

    @Volatile
    private var baseUrl: String = AppConfig.getDefaultBaseUrl()

    @Volatile
    private var retrofitInstance: Retrofit? = null

    @Volatile
    private var apiServiceInstance: SafeVisionApiService? = null

    @Volatile
    private var healthCheckServiceInstance: SafeVisionApiService? = null

    @Volatile
    private var applicationContext: Context? = null

    init {
        AppConfig.logStartupConfiguration(baseUrl)
    }

    fun init(context: Context) {
        applicationContext = context.applicationContext
    }

    fun setBaseUrl(newUrl: String) {
        val normalized = AppConfig.normalizeBaseUrl(newUrl)
        if (normalized != baseUrl) {
            Log.i(TAG, "BASE_URL_CHANGED: '$baseUrl' -> '$normalized'")
            synchronized(this) {
                baseUrl = normalized
                retrofitInstance = null
                apiServiceInstance = null
                healthCheckServiceInstance = null
            }
            AppConfig.logStartupConfiguration(normalized)
        }
    }

    fun getBaseUrl(): String = baseUrl

    fun resetToDefaultBaseUrl() {
        setBaseUrl(AppConfig.getDefaultBaseUrl())
    }

    private fun getOkHttpClient(timeoutSec: Long = 15): OkHttpClient {
        val loggingInterceptor = HttpLoggingInterceptor { message ->
            Log.d(TAG, message)
        }.apply {
            level = if (AppConfig.isDebug) {
                HttpLoggingInterceptor.Level.BASIC
            } else {
                HttpLoggingInterceptor.Level.NONE
            }
        }

        // Custom metrics / error classification interceptor
        val errorClassifierInterceptor = Interceptor { chain ->
            val request = chain.request()
            val startTime = System.nanoTime()
            try {
                val response: OkHttpResponse = chain.proceed(request)
                val durationMs = (System.nanoTime() - startTime) / 1e6
                if (AppConfig.isDebug) {
                    Log.d(TAG, "HTTP ${request.method} ${request.url.encodedPath} -> ${response.code} (${String.format("%.1f", durationMs)}ms)")
                }
                response
            } catch (e: Exception) {
                val durationMs = (System.nanoTime() - startTime) / 1e6
                Log.w(TAG, "HTTP_ERROR ${request.method} ${request.url.encodedPath} failed after ${String.format("%.1f", durationMs)}ms: ${e.javaClass.simpleName} - ${e.message}")
                throw e
            }
        }

        val builder = OkHttpClient.Builder()
            .addInterceptor(errorClassifierInterceptor)
            .addInterceptor(loggingInterceptor)
            .connectTimeout(timeoutSec, TimeUnit.SECONDS)
            .readTimeout(timeoutSec, TimeUnit.SECONDS)
            .writeTimeout(timeoutSec, TimeUnit.SECONDS)
            .callTimeout(timeoutSec * 2, TimeUnit.SECONDS)
            .retryOnConnectionFailure(true)

        return builder.build()
    }

    private fun getRetrofit(timeoutSec: Long = 15): Retrofit {
        return Retrofit.Builder()
            .baseUrl(baseUrl)
            .client(getOkHttpClient(timeoutSec))
            .addConverterFactory(GsonConverterFactory.create())
            .build()
    }

    val service: SafeVisionApiService
        get() = apiServiceInstance ?: synchronized(this) {
            apiServiceInstance ?: getRetrofit(60).create(SafeVisionApiService::class.java).also {
                apiServiceInstance = it
            }
        }

    val healthService: SafeVisionApiService
        get() = healthCheckServiceInstance ?: synchronized(this) {
            healthCheckServiceInstance ?: getRetrofit(5).create(SafeVisionApiService::class.java).also {
                healthCheckServiceInstance = it
            }
        }
}


