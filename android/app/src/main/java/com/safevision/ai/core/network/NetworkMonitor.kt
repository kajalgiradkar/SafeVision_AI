package com.safevision.ai.core.network

import android.content.Context
import android.net.ConnectivityManager
import android.net.Network
import android.net.NetworkCapabilities
import android.net.NetworkRequest
import android.os.Build
import android.util.Log
import com.safevision.ai.core.config.AppConfig
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

class NetworkMonitor(private val context: Context) { 

    companion object {
        private const val TAG = "SafeVision_Network"
    }

    private val connectivityManager =
        context.getSystemService(Context.CONNECTIVITY_SERVICE) as? ConnectivityManager

    private val _networkCapabilitiesState = MutableStateFlow(getCurrentNetworkSnapshot())
    val networkCapabilitiesState: StateFlow<NetworkState> = _networkCapabilitiesState.asStateFlow()

    private val _isDeviceOnline = MutableStateFlow(_networkCapabilitiesState.value.isNetworkConnected)
    val isDeviceOnline: StateFlow<Boolean> = _isDeviceOnline.asStateFlow()

    var onNetworkRestored: (() -> Unit)? = null

    private val networkCallback = object : ConnectivityManager.NetworkCallback() {
        override fun onAvailable(network: Network) {
            bindToWifiIfDebug()
            val snapshot = evaluateNetwork(network)
            Log.i(TAG, "NETWORK_EVENT: Network interface available ($network) - Transport: ${snapshot.transport}, Validated: ${snapshot.isInternetValidated}")
            _isDeviceOnline.value = snapshot.isNetworkConnected
            _networkCapabilitiesState.value = _networkCapabilitiesState.value.copy(
                isNetworkConnected = true,
                transport = snapshot.transport,
                isInternetValidated = snapshot.isInternetValidated
            )
            onNetworkRestored?.invoke()
        }

        override fun onLost(network: Network) {
            Log.w(TAG, "NETWORK_EVENT: Network interface lost ($network)")
            bindToWifiIfDebug()
            val snapshot = getCurrentNetworkSnapshot()
            _isDeviceOnline.value = snapshot.isNetworkConnected
            _networkCapabilitiesState.value = _networkCapabilitiesState.value.copy(
                isNetworkConnected = snapshot.isNetworkConnected,
                transport = snapshot.transport,
                isInternetValidated = snapshot.isInternetValidated,
                status = if (snapshot.isNetworkConnected) _networkCapabilitiesState.value.status else NetworkStatus.DEVICE_OFFLINE,
                isBackendReachable = if (snapshot.isNetworkConnected) _networkCapabilitiesState.value.isBackendReachable else false
            )
        }

        override fun onCapabilitiesChanged(network: Network, networkCapabilities: NetworkCapabilities) {
            bindToWifiIfDebug()
            val snapshot = getCurrentNetworkSnapshot()
            Log.i(TAG, "NETWORK_CAPABILITIES_CHANGED: transport=${snapshot.transport}, isConnected=${snapshot.isNetworkConnected}, validated=${snapshot.isInternetValidated}")

            val currentStatus = _networkCapabilitiesState.value.status
            val newStatus = when {
                !snapshot.isNetworkConnected -> NetworkStatus.DEVICE_OFFLINE
                !snapshot.isInternetValidated && snapshot.status == NetworkStatus.WIFI_AVAILABLE_NO_INTERNET -> NetworkStatus.WIFI_AVAILABLE_NO_INTERNET
                currentStatus == NetworkStatus.DEVICE_OFFLINE -> NetworkStatus.CONNECTING
                else -> currentStatus
            }

            _isDeviceOnline.value = snapshot.isNetworkConnected
            _networkCapabilitiesState.value = _networkCapabilitiesState.value.copy(
                isNetworkConnected = snapshot.isNetworkConnected,
                transport = snapshot.transport,
                isInternetValidated = snapshot.isInternetValidated,
                status = newStatus
            )
        }
    }

    private var isRegistered = false

    fun bindToWifiIfDebug() {
        if (!AppConfig.isDebug || connectivityManager == null) return
        try {
            val wifiNet = connectivityManager.allNetworks.firstOrNull { net ->
                connectivityManager.getNetworkCapabilities(net)?.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) == true
            }
            if (wifiNet != null) {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
                    val bound = connectivityManager.bindProcessToNetwork(wifiNet)
                    Log.i(TAG, "BIND_PROCESS_TO_WIFI: bound=$bound ($wifiNet)")
                }
            }
        } catch (e: Exception) {
            Log.w(TAG, "Failed binding process to Wi-Fi: ${e.message}")
        }
    }

    fun startMonitoring() {
        if (isRegistered || connectivityManager == null) return
        try {
            bindToWifiIfDebug()
            // Update snapshot immediately upon start
            val snapshot = getCurrentNetworkSnapshot()
            _networkCapabilitiesState.value = snapshot
            _isDeviceOnline.value = snapshot.isNetworkConnected
            Log.i(TAG, "NETWORK_MONITOR_INITIAL_STATE: transport=${snapshot.transport}, connected=${snapshot.isNetworkConnected}, validated=${snapshot.isInternetValidated}")

            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.N) {
                connectivityManager.registerDefaultNetworkCallback(networkCallback)
            } else {
                val request = NetworkRequest.Builder()
                    .addCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
                    .build()
                connectivityManager.registerNetworkCallback(request, networkCallback)
            }
            isRegistered = true
            Log.d(TAG, "NETWORK_MONITOR_STARTED: Network callback registered")
        } catch (e: Exception) {
            Log.e(TAG, "Failed to start network monitoring: ${e.message}", e)
        }
    }

    fun stopMonitoring() {
        if (!isRegistered || connectivityManager == null) return
        try {
            connectivityManager.unregisterNetworkCallback(networkCallback)
            isRegistered = false
            Log.d(TAG, "NETWORK_MONITOR_STOPPED")
        } catch (e: Exception) {
            Log.w(TAG, "Error unregistering network callback: ${e.message}")
        }
    }

    fun getCurrentNetworkSnapshot(): NetworkState {
        val cm = connectivityManager ?: return NetworkState(
            status = NetworkStatus.DEVICE_OFFLINE,
            transport = NetworkTransport.NONE,
            isNetworkConnected = false,
            isInternetValidated = false
        )

        var hasWifi = false
        var hasCellular = false
        var hasEthernet = false
        var hasOther = false
        var isAnyConnected = false
        var isAnyInternet = false
        var isAnyValidated = false

        // 1. Check ConnectivityManager active and available networks
        val allNetworks = cm.allNetworks
        for (network in allNetworks) {
            val caps = cm.getNetworkCapabilities(network) ?: continue
            val hasInternet = caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
            val isValidated = caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED)

            if (hasInternet) isAnyInternet = true
            if (isValidated) isAnyValidated = true

            if (caps.hasTransport(NetworkCapabilities.TRANSPORT_WIFI)) {
                hasWifi = true
                isAnyConnected = true
            } else if (caps.hasTransport(NetworkCapabilities.TRANSPORT_ETHERNET)) {
                hasEthernet = true
                isAnyConnected = true
            } else if (caps.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR)) {
                hasCellular = true
                isAnyConnected = true
            } else {
                hasOther = true
                isAnyConnected = true
            }
        }

        // 2. Cross-verify with WifiManager for connected Wi-Fi state
        try {
            val wifiManager = context.applicationContext.getSystemService(Context.WIFI_SERVICE) as? android.net.wifi.WifiManager
            @Suppress("DEPRECATION")
            val wifiInfo = wifiManager?.connectionInfo
            if (wifiManager?.isWifiEnabled == true && wifiInfo != null && wifiInfo.networkId != -1) {
                hasWifi = true
                isAnyConnected = true
            }
        } catch (_: Exception) { }

        if (!isAnyConnected) {
            return NetworkState(
                status = NetworkStatus.DEVICE_OFFLINE,
                transport = NetworkTransport.NONE,
                isNetworkConnected = false,
                isInternetValidated = false
            )
        }

        val resolvedTransport = when {
            hasWifi -> NetworkTransport.WIFI
            hasEthernet -> NetworkTransport.ETHERNET
            hasCellular -> NetworkTransport.CELLULAR
            hasOther -> NetworkTransport.OTHER
            else -> NetworkTransport.NONE
        }

        val status = when {
            !isAnyInternet -> NetworkStatus.WIFI_AVAILABLE_NO_INTERNET
            isAnyValidated -> NetworkStatus.INTERNET_AVAILABLE
            else -> NetworkStatus.CONNECTING
        }

        return NetworkState(
            status = status,
            transport = resolvedTransport,
            isNetworkConnected = true,
            isInternetValidated = isAnyValidated
        )
    }

    private fun evaluateNetwork(network: Network): NetworkState {
        return getCurrentNetworkSnapshot()
    }

    private fun evaluateCapabilities(caps: NetworkCapabilities): NetworkState {
        return getCurrentNetworkSnapshot()
    }

    private fun resolveTransport(caps: NetworkCapabilities): NetworkTransport {
        return when {
            caps.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) -> NetworkTransport.WIFI
            caps.hasTransport(NetworkCapabilities.TRANSPORT_ETHERNET) -> NetworkTransport.ETHERNET
            caps.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR) -> NetworkTransport.CELLULAR
            else -> NetworkTransport.OTHER
        }
    }
}

