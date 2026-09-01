package com.safevision.ai.ui.viewmodel

import android.app.Application
import android.util.Log
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.safevision.ai.core.config.AppConfig
import com.safevision.ai.core.network.NetworkMonitor
import com.safevision.ai.core.network.NetworkState
import com.safevision.ai.core.network.NetworkStatus
import com.safevision.ai.core.network.RetryPolicy
import com.safevision.ai.data.api.ApiClient
import com.safevision.ai.data.model.*
import com.safevision.ai.data.repository.EmergencyRepository
import com.safevision.ai.data.repository.NavigationRepository
import com.safevision.ai.data.repository.SceneRepository
import com.safevision.ai.data.repository.UserAccountRepository
import com.safevision.ai.domain.emergency.SmsDispatcher
import com.safevision.ai.domain.emergency.SmsDispatchResult
import com.safevision.ai.domain.emergency.SmsDeliveryMethod
import com.safevision.ai.domain.location.LocationTracker
import com.safevision.ai.domain.navigation.TurnByTurnNavigator
import com.safevision.ai.domain.voice.ParsedVoiceCommand
import com.safevision.ai.domain.voice.VoiceCommandParser
import com.safevision.ai.domain.voice.VoiceIntentType
import com.safevision.ai.domain.voice.VoiceManager
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import java.io.File
import java.util.concurrent.atomic.AtomicBoolean

data class SafeVisionUiState(
    val currentScreen: String = "MAIN", // MAIN, NAVIGATION, EMERGENCY, CAMERA
    val location: LocationReading = LocationReading(latitude = 0.0, longitude = 0.0, accuracy = 0.0f, providerType = LocationProviderType.UNAVAILABLE),
    val language: AppLanguage = AppLanguage.ENGLISH,
    val userProfile: UserProfile = UserProfile(),
    val showUserProfileDialog: Boolean = false,

    val navigationState: NavigationState = NavigationState.IDLE,
    val candidateRoutes: List<Route> = emptyList(),
    val selectedRoute: Route? = null,
    val activeGuidance: NavigationGuidance? = null,
    val emergencyStatus: EmergencyStatus = EmergencyStatus.IDLE,
    val emergencyContact: EmergencyContact? = null,
    val isEmergencyDispatching: Boolean = false,
    val smsDispatchResult: SmsDispatchResult? = null,
    val hasContactsPermission: Boolean = false,
    val manualPhoneInput: String = "",
    val showManualPhoneInput: Boolean = false,
    val sceneCaption: String = "",
    val sceneAnnouncement: String = "",
    val isAnalyzingScene: Boolean = false,
    val isListening: Boolean = false,
    val lastSpokenText: String = "",
    val statusMessage: String = "SafeVision AI Ready.",
    val networkState: NetworkState = NetworkState(),
    val backendBaseUrl: String = ApiClient.getBaseUrl(),
    val isOfflineNavigationFallback: Boolean = false
) {
    val backendConnected: Boolean
        get() = networkState.isOperational
}

class MainViewModel(application: Application) : AndroidViewModel(application) {

    companion object {
        private const val TAG_SCENE = "SafeVision_Scene"
        private const val TAG_NAV = "SafeVision_NAV"
        private const val TAG_EMERGENCY = "SafeVision_Emergency"
        private const val TAG_LOCATION = "SafeVision_Location"
        private const val TAG_BACKEND = "SafeVision_Backend"
    }

    private val locationTracker = LocationTracker(application)
    val voiceManager = VoiceManager(application)
    private val navigator = TurnByTurnNavigator()
    private val networkMonitor = NetworkMonitor(application)
    private val retryPolicy = RetryPolicy()

    private val navigationRepo = NavigationRepository()
    private val emergencyRepo = EmergencyRepository()
    private val sceneRepo = SceneRepository()
    private val userAccountRepo = UserAccountRepository(application.applicationContext)

    private val _uiState = MutableStateFlow(
        SafeVisionUiState(
            networkState = networkMonitor.getCurrentNetworkSnapshot().copy(resolvedBaseUrl = ApiClient.getBaseUrl()),
            backendBaseUrl = ApiClient.getBaseUrl(),
            userProfile = userAccountRepo.getLocalUserProfile()
        )
    )
    val uiState: StateFlow<SafeVisionUiState> = _uiState.asStateFlow()

    private var lastSceneAnnouncementTime = 0L
    private var healthCheckJob: Job? = null
    private var isBackendSyncInProgress = AtomicBoolean(false)
    private var pendingGpsUpdate: LocationReading? = null

    init {
        // 1. Observe Network Capabilities & Interfaces
        networkMonitor.startMonitoring()
        networkMonitor.onNetworkRestored = {
            Log.i(TAG_BACKEND, "NETWORK_RESTORED_CALLBACK: Resetting retry backoff and checking health")
            retryPolicy.reset()
            triggerHealthCheckWithBackoff()
        }

        viewModelScope.launch {
            networkMonitor.networkCapabilitiesState.collect { netSnapshot ->
                val current = _uiState.value.networkState
                val updatedStatus = when {
                    !netSnapshot.isNetworkConnected -> NetworkStatus.DEVICE_OFFLINE
                    !netSnapshot.isInternetValidated && netSnapshot.status == NetworkStatus.WIFI_AVAILABLE_NO_INTERNET -> NetworkStatus.WIFI_AVAILABLE_NO_INTERNET
                    current.isBackendReachable -> NetworkStatus.BACKEND_READY
                    current.status == NetworkStatus.DEVICE_OFFLINE && netSnapshot.isNetworkConnected -> NetworkStatus.CONNECTING
                    else -> current.status
                }

                _uiState.value = _uiState.value.copy(
                    networkState = current.copy(
                        transport = netSnapshot.transport,
                        isNetworkConnected = netSnapshot.isNetworkConnected,
                        isInternetValidated = netSnapshot.isInternetValidated,
                        status = updatedStatus,
                        resolvedBaseUrl = ApiClient.getBaseUrl()
                    )
                )
            }
        }

        // 2. Observe Location Updates & Feed Local Navigator
        viewModelScope.launch {
            locationTracker.currentLocation.collect { reading ->
                _uiState.value = _uiState.value.copy(location = reading)

                // Feed live GPS coordinates to turn-by-turn navigation engine
                if (_uiState.value.navigationState == NavigationState.NAVIGATING && reading.latitude != 0.0) {
                    Log.d(TAG_NAV, "GPS_FEED: lat=${reading.latitude}, lng=${reading.longitude}, accuracy=${reading.accuracy}m, state=${_uiState.value.navigationState}")

                    // 1. Local autonomous navigator fast-path (Works OFFLINE and ONLINE)
                    val guidance = navigator.updateLocation(reading.latitude, reading.longitude, reading.accuracy)
                    if (guidance != null) {
                        _uiState.value = _uiState.value.copy(activeGuidance = guidance)
                        voiceManager.speak(guidance.instruction, flush = false, utteranceIdPrefix = "NAV")

                        if (guidance.eventType == GuidanceEventType.ARRIVED) {
                            Log.d(TAG_NAV, "NAV_STATE_CHANGE: NAVIGATING -> ARRIVED (Local Engine)")
                            _uiState.value = _uiState.value.copy(navigationState = NavigationState.ARRIVED)
                        } else if (guidance.eventType == GuidanceEventType.OFF_ROUTE) {
                            handleOffRouteDeviation(reading)
                        }
                    }

                    // 2. Coalesced Asynchronous Backend Sync
                    syncLocationWithBackend(reading)
                }
            }
        }

        // 3. Observe Voice Listening State
        viewModelScope.launch {
            voiceManager.isListening.collect { listening ->
                _uiState.value = _uiState.value.copy(isListening = listening)
            }
        }

        // 4. Hook Voice Callbacks
        voiceManager.onSpeechRecognized = { recognizedText ->
            handleUserVoiceInput(recognizedText)
        }
        voiceManager.onSpeechError = { errorMsg ->
            _uiState.value = _uiState.value.copy(statusMessage = errorMsg)
        }

        // 5. Start location tracking
        locationTracker.startTracking()

        // 6. Asynchronous Health Check with Automatic Exponential Retry
        triggerHealthCheckWithBackoff()
    }

    // ─── Reactive Backend Health & Automatic Reconnect ───────────────────────

    fun checkBackendHealth() {
        retryPolicy.reset()
        triggerHealthCheckWithBackoff()
    }

    private fun triggerHealthCheckWithBackoff() {
        healthCheckJob?.cancel()
        healthCheckJob = viewModelScope.launch {
            checkBackendHealthOnce()
        }
    }

    private data class HealthCheckResult(
        val isSuccess: Boolean,
        val statusCode: Int,
        val errorDetail: String?,
        val responseBody: String?
    )

    private suspend fun checkBackendHealthOnce() {
        val currentNet = networkMonitor.getCurrentNetworkSnapshot()
        val currentUrl = ApiClient.getBaseUrl()
        val targetHealthUrl = "${currentUrl}health"

        if (!currentNet.isNetworkConnected) {
            val now = System.currentTimeMillis()
            _uiState.value = _uiState.value.copy(
                networkState = currentNet.copy(
                    status = NetworkStatus.DEVICE_OFFLINE,
                    isBackendReachable = false,
                    lastCheckedTimeMs = now,
                    resolvedBaseUrl = currentUrl
                ),
                statusMessage = NetworkStatus.DEVICE_OFFLINE.getActionableMessage(_uiState.value.language)
            )
            Log.w(TAG_BACKEND, "HEALTH_CHECK_SKIPPED: Device has no active network interface.")
            return
        }

        _uiState.value = _uiState.value.copy(
            networkState = _uiState.value.networkState.copy(
                status = NetworkStatus.CONNECTING,
                transport = currentNet.transport,
                isNetworkConnected = true,
                resolvedBaseUrl = currentUrl
            ),
            statusMessage = NetworkStatus.CONNECTING.getActionableMessage(_uiState.value.language)
        )

        val result = withContext(Dispatchers.IO) {
            try {
                Log.i(TAG_BACKEND, "HEALTH_CHECK_REQUEST: GET $targetHealthUrl (Transport: ${currentNet.transport.displayName}, Validated: ${currentNet.isInternetValidated})")
                val response = ApiClient.healthService.checkHealth()
                val code = response.code()
                if (response.isSuccessful && response.body() != null) {
                    val body = response.body()!!
                    Log.i(TAG_BACKEND, "HEALTH_CHECK_SUCCESS [HTTP $code]: status='${body.status}', service='${body.service}', version='${body.version}', env='${body.environment}' from $targetHealthUrl")
                    HealthCheckResult(true, code, null, "status=${body.status}, env=${body.environment}")
                } else {
                    val err = response.errorBody()?.string() ?: response.message()
                    Log.w(TAG_BACKEND, "HEALTH_CHECK_HTTP_ERROR [HTTP $code]: $err from $targetHealthUrl")
                    HealthCheckResult(false, code, "HTTP $code: $err", err)
                }
            } catch (e: java.net.SocketTimeoutException) {
                Log.w(TAG_BACKEND, "HEALTH_CHECK_TIMEOUT from $targetHealthUrl: ${e.javaClass.simpleName} - ${e.message}")
                HealthCheckResult(false, 408, "Request timed out (${e.message})", null)
            } catch (e: java.net.UnknownHostException) {
                Log.w(TAG_BACKEND, "HEALTH_CHECK_DNS_FAILED from $targetHealthUrl: UnknownHostException - ${e.message}")
                HealthCheckResult(false, 0, "DNS lookup failed: ${e.message}", null)
            } catch (e: java.net.ConnectException) {
                Log.w(TAG_BACKEND, "HEALTH_CHECK_CONNECT_REFUSED from $targetHealthUrl: ConnectException - ${e.message}")
                HealthCheckResult(false, 0, "Connection refused: ${e.message}", null)
            } catch (e: Exception) {
                Log.w(TAG_BACKEND, "HEALTH_CHECK_FAILED from $targetHealthUrl: ${e.javaClass.name} - ${e.message}", e)
                HealthCheckResult(false, 0, "${e.javaClass.simpleName}: ${e.message}", null)
            }
        }

        val now = System.currentTimeMillis()

        if (result.isSuccess) {
            retryPolicy.reset()
            _uiState.value = _uiState.value.copy(
                networkState = NetworkState(
                    status = NetworkStatus.BACKEND_READY,
                    transport = currentNet.transport,
                    isNetworkConnected = true,
                    isInternetValidated = true,
                    isBackendReachable = true,
                    lastHttpStatus = result.statusCode,
                    lastCheckedTimeMs = now,
                    lastSuccessTimeMs = now,
                    retryAttempt = 0,
                    resolvedBaseUrl = currentUrl
                ),
                statusMessage = NetworkStatus.BACKEND_READY.getActionableMessage(_uiState.value.language)
            )
            Log.i(TAG_BACKEND, "DEVICE ONLINE + BACKEND CONNECTED to $currentUrl (HTTP ${result.statusCode})")
        } else {
            val nextStatus = when (result.statusCode) {
                408 -> NetworkStatus.SERVER_TIMEOUT
                in 500..599 -> NetworkStatus.HTTP_ERROR
                else -> NetworkStatus.SERVER_UNREACHABLE
            }
            val currentAttempt = retryPolicy.getCurrentAttempt()
            val canRetry = retryPolicy.canRetry()

            if (canRetry) {
                val delayMs = retryPolicy.getNextDelayMs()
                _uiState.value = _uiState.value.copy(
                    networkState = NetworkState(
                        status = nextStatus,
                        transport = currentNet.transport,
                        isNetworkConnected = true,
                        isInternetValidated = currentNet.isInternetValidated,
                        isBackendReachable = false,
                        lastHttpStatus = result.statusCode,
                        errorMessage = result.errorDetail,
                        lastCheckedTimeMs = now,
                        lastSuccessTimeMs = _uiState.value.networkState.lastSuccessTimeMs,
                        retryAttempt = currentAttempt + 1,
                        resolvedBaseUrl = currentUrl
                    ),
                    statusMessage = "Connecting to backend (attempt ${currentAttempt + 1}/${retryPolicy.getMaxAttempts()})..."
                )

                Log.w(
                    TAG_BACKEND,
                    "HEALTH_CHECK_FAILED ($nextStatus, code=${result.statusCode}): ${result.errorDetail}. Retrying in ${delayMs}ms (attempt #${currentAttempt + 1} of ${retryPolicy.getMaxAttempts()})"
                )

                // Schedule bounded exponential backoff retry
                delay(delayMs)
                checkBackendHealthOnce()
            } else {
                // Max retries exceeded (3 attempts): Stop automatic retry and show actionable unavailable state
                _uiState.value = _uiState.value.copy(
                    networkState = NetworkState(
                        status = NetworkStatus.SERVER_UNREACHABLE,
                        transport = currentNet.transport,
                        isNetworkConnected = true,
                        isInternetValidated = currentNet.isInternetValidated,
                        isBackendReachable = false,
                        lastHttpStatus = result.statusCode,
                        errorMessage = result.errorDetail ?: "Backend unreachable after ${retryPolicy.getMaxAttempts()} attempts",
                        lastCheckedTimeMs = now,
                        lastSuccessTimeMs = _uiState.value.networkState.lastSuccessTimeMs,
                        retryAttempt = retryPolicy.getMaxAttempts(),
                        resolvedBaseUrl = currentUrl
                    ),
                    statusMessage = "Backend unavailable. Please check server IP or tap Reconnect."
                )
                Log.w(
                    TAG_BACKEND,
                    "HEALTH_CHECK_STOPPED: Maximum ${retryPolicy.getMaxAttempts()} attempts reached. Automatic retrying stopped. Tap Reconnect to retry."
                )
            }
        }
    }

    fun setBackendUrl(url: String) {
        val cleanUrl = AppConfig.normalizeBaseUrl(url)
        Log.i(TAG_BACKEND, "USER_SET_BACKEND_URL: $cleanUrl")
        ApiClient.setBaseUrl(cleanUrl)
        _uiState.value = _uiState.value.copy(
            backendBaseUrl = cleanUrl,
            networkState = _uiState.value.networkState.copy(
                status = NetworkStatus.CONNECTING,
                resolvedBaseUrl = cleanUrl
            )
        )
        retryPolicy.reset()
        triggerHealthCheckWithBackoff()
    }

    // ─── Resilient Location Syncing & Off-Route Handling ─────────────────────

    private fun syncLocationWithBackend(reading: LocationReading) {
        pendingGpsUpdate = reading
        if (!_uiState.value.networkState.isOperational) {
            _uiState.value = _uiState.value.copy(isOfflineNavigationFallback = true)
            return
        }

        if (isBackendSyncInProgress.compareAndSet(false, true)) {
            viewModelScope.launch {
                val toSend = pendingGpsUpdate ?: reading
                pendingGpsUpdate = null
                try {
                    val updateResult = navigationRepo.updateLocation(toSend.latitude, toSend.longitude)
                    updateResult.onSuccess { backendUpdate ->
                        _uiState.value = _uiState.value.copy(isOfflineNavigationFallback = false)
                        if (backendUpdate.isOffRoute && _uiState.value.navigationState == NavigationState.NAVIGATING) {
                            handleOffRouteDeviation(toSend)
                        } else if (backendUpdate.isArrived && _uiState.value.navigationState != NavigationState.ARRIVED) {
                            _uiState.value = _uiState.value.copy(navigationState = NavigationState.ARRIVED)
                            voiceManager.speak(backendUpdate.instruction, flush = true, utteranceIdPrefix = "NAV")
                        }
                    }.onFailure {
                        _uiState.value = _uiState.value.copy(isOfflineNavigationFallback = true)
                    }
                } catch (e: Exception) {
                    _uiState.value = _uiState.value.copy(isOfflineNavigationFallback = true)
                } finally {
                    isBackendSyncInProgress.set(false)
                }
            }
        }
    }

    private fun handleOffRouteDeviation(reading: LocationReading) {
        if (_uiState.value.navigationState != NavigationState.NAVIGATING) return
        Log.w("OFF_ROUTE", "lat=${reading.latitude}, lng=${reading.longitude}, accuracy=${reading.accuracy}m. Initiating reroute.")
        _uiState.value = _uiState.value.copy(navigationState = NavigationState.OFF_ROUTE)

        voiceManager.speak(localize(
            "Off route. Recalculating safest path.",
            "आप मार्ग से भटक गए हैं। नया रास्ता खोजा जा रहा है।",
            "मार्ग बदलला आहे. नवीन सुरक्षित मार्ग शोधत आहे."
        ), flush = true, utteranceIdPrefix = "NAV")

        viewModelScope.launch {
            Log.i("REROUTE_STARTED", "origin=(${reading.latitude}, ${reading.longitude})")
            val rerouteResult = navigationRepo.reroute(reading.latitude, reading.longitude)
            rerouteResult.onSuccess { rerouteResp ->
                if (rerouteResp.routes.isNotEmpty()) {
                    val newRoute = rerouteResp.routes.firstOrNull { it.isRecommended } ?: rerouteResp.routes.first()
                    Log.i("REROUTE_SUCCESS", "newRoute_id=${newRoute.routeId}, summary='${newRoute.summary}', score=${newRoute.accessibilityScore}")
                    _uiState.value = _uiState.value.copy(
                        candidateRoutes = rerouteResp.routes,
                        selectedRoute = newRoute,
                        navigationState = NavigationState.NAVIGATING
                    )
                    val newGuidance = navigator.startNavigation(newRoute, rerouteResp.destinationAddress)
                    _uiState.value = _uiState.value.copy(activeGuidance = newGuidance)
                    voiceManager.speak("New route selected. ${newGuidance?.instruction ?: ""}", flush = true, utteranceIdPrefix = "NAV")
                }
            }.onFailure {
                Log.w(TAG_NAV, "NAV_REROUTE_FAILED: Continuing with local offline navigation")
                _uiState.value = _uiState.value.copy(navigationState = NavigationState.NAVIGATING)
            }
        }
    }

    // ─── Language ─────────────────────────────────────────────────────────────

    fun setLanguage(language: AppLanguage) {
        _uiState.value = _uiState.value.copy(language = language)
        voiceManager.setLanguage(language)
        val prompt = when (language) {
            AppLanguage.ENGLISH -> "Language set to English."
            AppLanguage.HINDI -> "भाषा हिंदी सेट की गई है।"
            AppLanguage.MARATHI -> "भाषा मराठी सेट केली आहे."
        }
        voiceManager.speak(prompt)
    }

    // ─── Voice Interaction ───────────────────────────────────────────────────

    fun startListening() { voiceManager.startListening() }
    fun stopListening() { voiceManager.stopListening() }

    fun handleUserVoiceInput(input: String) {
        val parsed = VoiceCommandParser.parse(input)
        executeCommand(parsed)
    }

    fun executeCommand(command: ParsedVoiceCommand) {
        when (command.intent) {
            VoiceIntentType.NAVIGATION -> {
                val dest = command.destination
                if (!dest.isNullOrBlank()) {
                    startNavigationTo(dest)
                } else {
                    voiceManager.speak(localize(
                        "Please specify a destination.",
                        "कृपया गंतव्य स्थान बताएं।",
                        "कृपया गंतव्य स्थान सांगा."
                    ))
                }
            }
            VoiceIntentType.LOCATION -> speakCurrentLocation()
            VoiceIntentType.EMERGENCY -> triggerEmergency()
            VoiceIntentType.CONFIRM -> {
                if (_uiState.value.emergencyStatus == EmergencyStatus.CONFIRMATION_REQUIRED) {
                    confirmEmergency()
                }
            }
            VoiceIntentType.CANCEL -> {
                if (_uiState.value.emergencyStatus == EmergencyStatus.CONFIRMATION_REQUIRED) {
                    cancelEmergency()
                }
            }
            VoiceIntentType.STOP -> stopNavigation()
            VoiceIntentType.REPEAT -> repeatLastAnnouncement()
            VoiceIntentType.SCENE -> navigateToScreen("CAMERA")
            VoiceIntentType.TEXT_READER -> navigateToScreen("TEXT_READER")
            VoiceIntentType.CURRENCY -> navigateToScreen("CURRENCY")
            VoiceIntentType.UNKNOWN -> {
                voiceManager.speak(localize(
                    "Command not recognized. Please try again.",
                    "आदेश समझ नहीं आया। कृपया पुनः प्रयास करें।",
                    "आदेश समजला नाही. कृपया पुन्हा प्रयत्न करा."
                ))
            }
        }
    }


    // ─── Safe Path Navigation ────────────────────────────────────────────────

    fun startNavigationTo(destination: String) {
        val exactDest = destination.trim()
        Log.i("DESTINATION_INPUT", "exact='$exactDest', length=${exactDest.length}")

        if (exactDest.isEmpty()) {
            Log.w(TAG_NAV, "DESTINATION_INPUT_EMPTY: Destination is empty.")
            return
        }

        _uiState.value = _uiState.value.copy(
            navigationState = NavigationState.CALCULATING_ROUTES,
            statusMessage = "Acquiring GPS location for $exactDest..."
        )
        voiceManager.speak(localize(
            "Acquiring GPS location for $exactDest...",
            "$exactDest के लिए स्थान प्राप्त कर रहे हैं...",
            "$exactDest साठी स्थान मिळवत आहे..."
        ))

        viewModelScope.launch {
            // 1. Await fresh, valid GPS fix with timeout
            val fix = locationTracker.awaitFreshLocation(timeoutMs = 15000L, maxStalenessMs = 15000L)

            // 2. Reject if no valid GPS fix is obtained
            if (fix == null || !fix.isValidCoordinates()) {
                Log.e("ROUTE_REQUEST_BLOCKED_NO_GPS", "destination='$exactDest', reason='No valid GPS fix acquired within timeout'")
                _uiState.value = _uiState.value.copy(
                    navigationState = NavigationState.ERROR,
                    statusMessage = "Cannot calculate route: Waiting for accurate GPS location."
                )
                voiceManager.speak(localize(
                    "Unable to get current GPS location. Please check location permissions and GPS.",
                    "वर्तमान जीपीएस स्थान प्राप्त करने में असमर्थ। कृपया जीपीएस जांचें।",
                    "सध्याचे जीपीएस स्थान मिळवण्यात अक्षम. कृपया जीपीएस तपासा."
                ))
                return@launch
            }

            // 3. Handle weak GPS warning if accuracy is low
            if (fix.gpsReadiness == GpsReadinessState.GPS_WEAK || fix.accuracy > 40.0f) {
                Log.w("GPS_WEAK_ACCEPTED", "lat=${fix.latitude}, lng=${fix.longitude}, accuracy=${fix.accuracy}m")
                voiceManager.speak(localize(
                    "Location accuracy is low. Route may be approximate.",
                    "स्थान की सटीकता कम है। मार्ग अनुमानित हो सकता है।",
                    "स्थानाची अचूकता कमी आहे. मार्ग अंदाजे असू शकतो."
                ))
            }

            val originLat = fix.latitude
            val originLng = fix.longitude
            val originAcc = fix.accuracy
            val originAgeMs = System.currentTimeMillis() - fix.timestamp
            val originSource = fix.providerType.name

            // 4. Hard Safety Assertion: Ensure origin is valid and NOT an arbitrary fallback
            if (originLat == 0.0 || originLng == 0.0) {
                Log.e("ROUTE_REQUEST_BLOCKED_NO_GPS", "destination='$exactDest', reason='Zero coordinates'")
                return@launch
            }

            Log.i(
                "ROUTE_REQUEST_ORIGIN",
                "latitude=$originLat, longitude=$originLng, accuracy=${originAcc}m, age=${originAgeMs}ms, source='$originSource'"
            )
            Log.i("DESTINATION_REQUEST", "exact='$exactDest', origin=($originLat, $originLng), backendUrl='${ApiClient.getBaseUrl()}'")

            _uiState.value = _uiState.value.copy(
                statusMessage = "Finding safest accessible routes to $exactDest..."
            )

            val result = navigationRepo.searchAndRankRoutes(
                originLat = originLat,
                originLng = originLng,
                destination = exactDest
            )

            result.onSuccess { response ->
                if (response.routes.isNotEmpty()) {
                    Log.i("ROUTE_SEARCH_SUCCESS", "Found ${response.routes.size} routes for '$exactDest'")
                    val safestRoute = response.routes.firstOrNull { it.isRecommended }
                        ?: response.routes.first()

                    Log.i(
                        "ROUTE_SELECTED",
                        "route_id=${safestRoute.routeId}, score=${safestRoute.accessibilityScore}/100, summary='${safestRoute.summary}', dist_meters=${safestRoute.distanceMeters}, dist_text='${safestRoute.distanceText}', steps_count=${safestRoute.steps.size}"
                    )

                    val initialGuidance = navigator.startNavigation(safestRoute, exactDest)
                    if (initialGuidance == null) {
                        Log.e(TAG_NAV, "NAVIGATION_START_FAILED: Could not start navigator for route ${safestRoute.routeId}")
                        _uiState.value = _uiState.value.copy(
                            navigationState = NavigationState.ERROR,
                            statusMessage = "Failed to initialize navigation route."
                        )
                        return@onSuccess
                    }

                    _uiState.value = _uiState.value.copy(
                        candidateRoutes = response.routes,
                        selectedRoute = safestRoute,
                        activeGuidance = initialGuidance,
                        navigationState = NavigationState.NAVIGATING,
                        currentScreen = "NAVIGATION"
                    )

                    // Synchronize backend navigation session asynchronously
                    viewModelScope.launch {
                        navigationRepo.startNavigationSession(
                            routeId = safestRoute.routeId,
                            destination = exactDest
                        )
                    }

                    val startInstruction = initialGuidance.instruction
                    voiceManager.speak(startInstruction, flush = true, utteranceIdPrefix = "NAV")
                } else {
                    _uiState.value = _uiState.value.copy(navigationState = NavigationState.ERROR)
                    voiceManager.speak(localize(
                        "No accessible routes found for $exactDest.",
                        "$exactDest के लिए कोई सुरक्षित मार्ग नहीं मिला।",
                        "$exactDest साठी कोणताही सुरक्षित मार्ग सापडला नाही."
                    ))
                }
            }.onFailure { err ->
                Log.e(TAG_NAV, "NAV_FAILURE: ${err.message}")
                _uiState.value = _uiState.value.copy(
                    navigationState = NavigationState.ERROR,
                    statusMessage = "Navigation service error: ${err.message}"
                )
                voiceManager.speak(localize(
                    "Navigation service unavailable. Please check internet connection.",
                    "नेविगेशन सेवा अनुपलब्ध है। कृपया कनेक्शन जांचें।",
                    "नेव्हिगेशन सेवा अनुपलब्ध आहे. कृपया कनेक्शन तपासा."
                ))
            }
        }
    }

    fun stopNavigation() {
        Log.d(TAG_NAV, "NAV_STOP: Ending navigation session and clearing active route")
        navigator.stopNavigation()
        _uiState.value = _uiState.value.copy(
            navigationState = NavigationState.IDLE,
            selectedRoute = null,
            activeGuidance = null,
            currentScreen = "MAIN",
            statusMessage = "Navigation stopped."
        )
        viewModelScope.launch {
            navigationRepo.stopNavigationSession()
            navigationRepo.resetNavigation()
        }
        voiceManager.speak(localize(
            "Navigation stopped.",
            "नेविगेशन रोक दिया गया है।",
            "नेव्हिगेशन थांबवले आहे."
        ))
    }

    // ─── Emergency SOS & Contact Selection ───────────────────────────────────

    fun setEmergencyContact(contact: EmergencyContact) {
        Log.d(TAG_EMERGENCY, "EMERGENCY_CONTACT_SELECTED: name='${contact.name}', phone=${contact.redactedPhoneNumber}")
        _uiState.value = _uiState.value.copy(
            emergencyContact = contact,
            showManualPhoneInput = false,
            statusMessage = "Emergency contact selected: ${contact.name}"
        )
        voiceManager.speak(localize(
            "Emergency contact selected: ${contact.name}.",
            "आपातकालीन संपर्क चुना गया: ${contact.name}।",
            "आपत्कालीन संपर्क निवडला: ${contact.name}."
        ), flush = true, utteranceIdPrefix = "EMERGENCY")
    }

    fun clearEmergencyContact() {
        Log.d(TAG_EMERGENCY, "EMERGENCY_CONTACT_CLEARED")
        _uiState.value = _uiState.value.copy(
            emergencyContact = null,
            statusMessage = "Emergency contact cleared."
        )
    }

    fun setContactsPermissionGranted(granted: Boolean) {
        _uiState.value = _uiState.value.copy(hasContactsPermission = granted)
    }

    fun setManualPhoneInput(input: String) {
        _uiState.value = _uiState.value.copy(manualPhoneInput = input)
    }

    fun toggleManualPhoneInput(show: Boolean) {
        _uiState.value = _uiState.value.copy(showManualPhoneInput = show)
    }

    fun showUserProfileDialog(show: Boolean) {
        _uiState.value = _uiState.value.copy(showUserProfileDialog = show)
    }

    fun clearSmsDispatchResult() {
        _uiState.value = _uiState.value.copy(smsDispatchResult = null)
    }

    fun saveUserProfile(
        fullName: String,
        phoneNumber: String?,
        email: String?,
        emergencyNotes: String?
    ) {
        val current = _uiState.value.userProfile
        val updated = current.copy(
            fullName = fullName.trim(),
            phoneNumber = phoneNumber?.trim()?.ifBlank { null },
            email = email?.trim()?.ifBlank { null },
            emergencyNotes = emergencyNotes?.trim()?.ifBlank { null }
        )
        _uiState.value = _uiState.value.copy(
            userProfile = updated,
            showUserProfileDialog = false,
            statusMessage = "Profile saved for ${updated.fullName}."
        )

        viewModelScope.launch {
            userAccountRepo.saveUserProfile(updated)
            voiceManager.speak(
                localize(
                    "Profile saved for ${updated.fullName}.",
                    "${updated.fullName} के लिए प्रोफ़ाइल सहेजी गई।",
                    "${updated.fullName} यांच्यासाठी प्रोफाइल सेव्ह केले."
                ),
                flush = true,
                utteranceIdPrefix = "USER"
            )
        }
    }

    fun triggerEmergency() {
        Log.d(TAG_EMERGENCY, "EMERGENCY_TRIGGER_REQUESTED: Awaiting contact selection and confirmation")
        _uiState.value = _uiState.value.copy(
            emergencyStatus = EmergencyStatus.CONFIRMATION_REQUIRED,
            currentScreen = "EMERGENCY",
            isEmergencyDispatching = false,
            statusMessage = "Emergency alert ready. Please select an emergency contact."
        )
        voiceManager.speak(localize(
            "Emergency alert ready. Please select an emergency contact.",
            "आपातकालीन अलर्ट तैयार है। कृपया आपातकालीन संपर्क चुनें।",
            "आपत्कालीन अलर्ट तयार आहे. कृपया आपत्कालीन संपर्क निवडा."
        ), flush = true, utteranceIdPrefix = "EMERGENCY")
    }

    fun confirmEmergency() {
        // 1. Guard against duplicate dispatch
        if (_uiState.value.isEmergencyDispatching) {
            Log.w(TAG_EMERGENCY, "EMERGENCY_CONFIRM_BLOCKED: Dispatch already in progress")
            return
        }

        // 2. Validate contact selection
        val contact = _uiState.value.emergencyContact
        if (contact == null || contact.phoneNumber.isBlank()) {
            Log.w(TAG_EMERGENCY, "EMERGENCY_CONFIRM_BLOCKED: No emergency contact selected")
            _uiState.value = _uiState.value.copy(
                statusMessage = "Please select an emergency contact before confirming the SOS."
            )
            voiceManager.speak(localize(
                "Please select an emergency contact before confirming the SOS.",
                "एसओएस की पुष्टि करने से पहले कृपया एक आपातकालीन संपर्क चुनें।",
                "एसओएस निश्चित करण्यापूर्वी कृपया आपत्कालीन संपर्क निवडा."
            ), flush = true, utteranceIdPrefix = "EMERGENCY")
            return
        }

        // 3. Transition to DISPATCHING state
        _uiState.value = _uiState.value.copy(
            isEmergencyDispatching = true,
            statusMessage = "Acquiring fresh GPS location for emergency SOS..."
        )

        viewModelScope.launch {
            // 4. Bounded fresh location acquisition (prefer fresh GNSS, fallback to best network)
            val freshLoc = locationTracker.awaitFreshLocation(
                timeoutMs = 8000L,
                maxStalenessMs = 15000L,
                desiredAccuracyMeters = 50.0f
            ) ?: _uiState.value.location

            if (freshLoc.isValidCoordinates()) {
                _uiState.value = _uiState.value.copy(location = freshLoc)
            }

            val user = _uiState.value.userProfile
            val lat = if (freshLoc.latitude != 0.0) freshLoc.latitude else null
            val lng = if (freshLoc.longitude != 0.0) freshLoc.longitude else null
            val addr = freshLoc.address

            Log.d(
                TAG_EMERGENCY,
                "EMERGENCY_CONFIRMING: sender='${user.fullName}', lat=$lat, lng=$lng, accuracy=${freshLoc.accuracy}m, source=${freshLoc.sourceType.name}, addr='$addr', contact='${contact.name}', phone=${contact.redactedPhoneNumber}"
            )

            // 5. Dispatch Direct Cellular SMS via SIM card
            val smsResult = SmsDispatcher.dispatchEmergencySms(
                context = getApplication(),
                recipientPhoneNumber = contact.phoneNumber,
                userName = user.fullName.ifBlank { null },
                latitude = lat,
                longitude = lng,
                address = addr
            )

            // Activate on backend first
            emergencyRepo.activateEmergency()

            // Send confirm with contact, sender user name, and location
            val confirmResult = emergencyRepo.confirmEmergency(
                latitude = lat,
                longitude = lng,
                address = addr,
                contactName = contact.name,
                contactNumber = contact.phoneNumber,
                userName = user.fullName.ifBlank { null },
                userId = user.userId
            )

            val smsStatusDesc = when (smsResult.method) {
                SmsDeliveryMethod.DIRECT_SIM -> "Emergency SMS sent directly via SIM to ${contact.name}."
                SmsDeliveryMethod.NATIVE_APP_INTENT -> "SMS ready in messaging app for ${contact.name}."
                SmsDeliveryMethod.FAILED -> "Direct SMS delivery failed: ${smsResult.message}"
            }

            confirmResult.onSuccess { response ->
                Log.i(TAG_EMERGENCY, "EMERGENCY_DISPATCH_SUCCESS: ${response.message}, SMS: ${smsResult.method}")
                _uiState.value = _uiState.value.copy(
                    isEmergencyDispatching = false,
                    emergencyStatus = EmergencyStatus.ACTIVATED,
                    smsDispatchResult = smsResult,
                    statusMessage = "$smsStatusDesc Server alert active."
                )
                voiceManager.speak(localize(
                    "Emergency alert and SMS dispatched to ${contact.name}.",
                    "आपातकालीन अलर्ट और एसएमएस ${contact.name} को भेज दिया गया है।",
                    "आपत्कालीन अलर्ट आणि एसएमएस ${contact.name} यांना पाठवला आहे."
                ), flush = true, utteranceIdPrefix = "EMERGENCY")
            }.onFailure { error ->
                Log.w(TAG_EMERGENCY, "EMERGENCY_SERVER_FAILED_BUT_SMS_SENT: ${error.message}, SMS: ${smsResult.method}")
                _uiState.value = _uiState.value.copy(
                    isEmergencyDispatching = false,
                    emergencyStatus = if (smsResult.isSuccess) EmergencyStatus.ACTIVATED else EmergencyStatus.CONFIRMATION_REQUIRED,
                    smsDispatchResult = smsResult,
                    statusMessage = if (smsResult.isSuccess) {
                        "$smsStatusDesc (Server offline)."
                    } else {
                        "Emergency alert could not be dispatched: ${error.message ?: "Server unavailable"}"
                    }
                )
                if (smsResult.isSuccess) {
                    voiceManager.speak(localize(
                        "Emergency SMS sent directly to ${contact.name}.",
                        "आपातकालीन एसएमएस सीधे ${contact.name} को भेज दिया गया है।",
                        "आपत्कालीन एसएमएस थेट ${contact.name} यांना पाठवला आहे."
                    ), flush = true, utteranceIdPrefix = "EMERGENCY")
                } else {
                    voiceManager.speak(localize(
                        "Emergency alert could not be dispatched. Please try again.",
                        "आपातकालीन अलर्ट नहीं भेजा जा सका। कृपया पुनः प्रयास करें।",
                        "आपत्कालीन अलर्ट पाठवता आला नाही. कृपया पुन्हा प्रयत्न करा."
                    ), flush = true, utteranceIdPrefix = "EMERGENCY")
                }
            }
        }
    }

    fun cancelEmergency() {
        Log.d(TAG_EMERGENCY, "EMERGENCY_CANCELLED: No alert dispatched")
        _uiState.value = _uiState.value.copy(
            emergencyStatus = EmergencyStatus.CANCELLED,
            isEmergencyDispatching = false,
            currentScreen = "MAIN",
            statusMessage = "Emergency alert cancelled."
        )
        viewModelScope.launch { emergencyRepo.cancelEmergency() }
        voiceManager.speak(localize(
            "Emergency cancelled. No alert was sent.",
            "आपातकालीन अलर्ट रद्द कर दिया गया।",
            "कोणताही आपत्कालीन अलर्ट पाठवला नाही."
        ), flush = true, utteranceIdPrefix = "EMERGENCY")
    }

    // ─── Scene Understanding ─────────────────────────────────────────────────

    fun analyzeCameraFrame(imageFile: File) {
        val currentLang = _uiState.value.language
        _uiState.value = _uiState.value.copy(isAnalyzingScene = true)
        viewModelScope.launch {
            try {
                val result = sceneRepo.analyzeFrame(imageFile, lang = currentLang.code)
                _uiState.value = _uiState.value.copy(isAnalyzingScene = false)

                result.onSuccess { analysis ->
                    val announcement = com.safevision.ai.domain.scene.SceneLocalizer.buildAnnouncement(analysis, currentLang)

                    _uiState.value = _uiState.value.copy(
                        sceneCaption = analysis.caption,
                        sceneAnnouncement = announcement
                    )

                    val now = System.currentTimeMillis()
                    if (lastSceneAnnouncementTime == 0L || (now - lastSceneAnnouncementTime > 2000)) {
                        if (announcement.isNotBlank()) {
                            lastSceneAnnouncementTime = now
                            voiceManager.speak(announcement, flush = true, utteranceIdPrefix = "SCENE")
                        }
                    }
                }.onFailure { err ->
                    val errorMsg = localize(
                        "Scene analysis service is temporarily unavailable.",
                        "दृश्य विश्लेषण सेवा अस्थायी रूप से अनुपलब्ध है।",
                        "दृश्य विश्लेषण सेवा तात्पुरती अनुपलब्ध आहे."
                    )
                    _uiState.value = _uiState.value.copy(
                        sceneAnnouncement = errorMsg,
                        statusMessage = errorMsg
                    )
                    voiceManager.speak(errorMsg, flush = true, utteranceIdPrefix = "SCENE")
                }
            } finally {
                try { imageFile.delete() } catch (_: Exception) {}
            }
        }
    }



    // ─── Location Speech ─────────────────────────────────────────────────────

    fun speakCurrentLocation() {
        val loc = _uiState.value.location
        val providerText = if (loc.providerType == LocationProviderType.REAL_GPS) "GPS" else "network"

        val text = when {
            loc.gpsQuality == GpsQuality.LOCATION_PERMISSION_REQUIRED ->
                "Location permission was denied. Please grant location permission in phone settings."

            loc.gpsQuality == GpsQuality.GPS_DISABLED ->
                "Location services are disabled. Please enable GPS on your device."

            loc.latitude == 0.0 ->
                "Location is currently unavailable. Waiting for GPS satellite fix."

            !loc.address.isNullOrBlank() -> {
                "You are near ${loc.address}. Location accuracy is plus or minus ${loc.accuracy.toInt()} meters."
            }

            else -> {
                "I can determine your approximate $providerText location, but street-level address is currently unavailable."
            }
        }

        voiceManager.speak(text, flush = true, utteranceIdPrefix = "LOCATION")
    }

    fun repeatLastAnnouncement() {
        val last = voiceManager.lastSpokenText.value
        if (last.isNotBlank()) {
            voiceManager.speak(last)
        } else {
            voiceManager.speak(localize(
                "Nothing to repeat.",
                "दोहराने के लिए कुछ नहीं है।",
                "पुन्हा सांगण्यासाठी काहीही नाही."
            ))
        }
    }

    // ─── Currency Recognition Speech ─────────────────────────────────────────

    fun speakCurrencyPrompt(en: String, hi: String, mr: String) {
        voiceManager.speak(localize(en, hi, mr), flush = true, utteranceIdPrefix = "CURRENCY_PROMPT")
    }

    fun speakCurrencyConfirmed(announcement: String) {
        voiceManager.speak(announcement, flush = true, utteranceIdPrefix = "CURRENCY_CONFIRMED")
    }

    fun navigateToScreen(screen: String) {
        _uiState.value = _uiState.value.copy(currentScreen = screen)
    }

    private fun localize(en: String, hi: String, mr: String): String {
        return when (_uiState.value.language) {
            AppLanguage.ENGLISH -> en
            AppLanguage.HINDI -> hi
            AppLanguage.MARATHI -> mr
        }
    }

    override fun onCleared() {
        super.onCleared()
        locationTracker.stopTracking()
        networkMonitor.stopMonitoring()
        voiceManager.shutdown()
    }
}

