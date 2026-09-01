package com.safevision.ai.domain.navigation

import android.util.Log
import com.safevision.ai.data.model.*
import kotlin.math.*

class TurnByTurnNavigator {

    companion object {
        private const val TAG = "SafeVision_NAV"
        private const val APPROACH_THRESHOLD_METERS = 30.0
        private const val TURN_NOW_THRESHOLD_METERS = 12.0
        private const val ARRIVAL_THRESHOLD_METERS = 18.0
        private const val BASE_OFF_ROUTE_THRESHOLD_METERS = 50.0
        private const val OFF_ROUTE_CONSECUTIVE_CONFIRMATIONS = 3

        fun haversineDistanceMeters(
            lat1: Double, lon1: Double,
            lat2: Double, lon2: Double
        ): Double {
            val r = 6371000.0
            val dLat = Math.toRadians(lat2 - lat1)
            val dLon = Math.toRadians(lon2 - lon1)
            val a = sin(dLat / 2).pow(2) +
                    cos(Math.toRadians(lat1)) * cos(Math.toRadians(lat2)) *
                    sin(dLon / 2).pow(2)
            val c = 2 * atan2(sqrt(a), sqrt(1 - a))
            return r * c
        }

        fun pointToSegmentDistanceMeters(
            pLat: Double, pLng: Double,
            aLat: Double, aLng: Double,
            bLat: Double, bLng: Double
        ): Double {
            val abDist = haversineDistanceMeters(aLat, aLng, bLat, bLng)
            if (abDist == 0.0) return haversineDistanceMeters(pLat, pLng, aLat, aLng)

            val avgLat = Math.toRadians((aLat + bLat) / 2.0)
            val kx = 111320.0 * cos(avgLat)
            val ky = 110540.0

            val px = (pLng - aLng) * kx
            val py = (pLat - aLat) * ky
            val bx = (bLng - aLng) * kx
            val by = (bLat - aLat) * ky

            val segLenSq = bx * bx + by * by
            if (segLenSq == 0.0) return haversineDistanceMeters(pLat, pLng, aLat, aLng)

            val t = max(0.0, min(1.0, (px * bx + py * by) / segLenSq))
            val projLat = aLat + t * (bLat - aLat)
            val projLng = aLng + t * (bLng - aLng)

            return haversineDistanceMeters(pLat, pLng, projLat, projLng)
        }

        fun cleanInstruction(raw: String): String {
            var text = raw.replace(Regex("<[^>]*>"), " ")
            text = text.replace("&nbsp;", " ")
                .replace("&amp;", "and")
                .replace("&quot;", "\"")
                .replace("&#39;", "'")
                .replace(Regex("\\s+"), " ")
                .trim()
            return text
        }
    }

    private var activeRoute: Route? = null
    private var destinationName: String = ""
    private var currentStepIndex: Int = 0
    private var isNavigating: Boolean = false
    private var isArrived: Boolean = false
    private var consecutiveOffRouteCount: Int = 0

    private val announcedApproachSteps = mutableSetOf<Int>()
    private val announcedTurnNowSteps = mutableSetOf<Int>()

    fun startNavigation(route: Route, destination: String): NavigationGuidance? {
        activeRoute = route
        destinationName = destination
        currentStepIndex = 0
        isNavigating = true
        isArrived = false
        consecutiveOffRouteCount = 0
        announcedApproachSteps.clear()
        announcedTurnNowSteps.clear()

        val firstStep = route.steps.firstOrNull()
        val lastStep = route.steps.lastOrNull()
        val instruction = if (firstStep != null) cleanInstruction(firstStep.instruction) else "Head towards $destination"
        val dist = firstStep?.distanceMeters?.toDouble() ?: 0.0
        val remaining = route.distanceMeters.toDouble()

        Log.i(
            "ROUTE_LOADED",
            "route_id=${route.routeId}, summary='${route.summary}', dist_meters=${route.distanceMeters}, dist_text='${route.distanceText}', steps_count=${route.steps.size}, start=(${firstStep?.startLatitude}, ${firstStep?.startLongitude}), end=(${lastStep?.endLatitude}, ${lastStep?.endLongitude})"
        )
        Log.i(
            "NAVIGATION_START",
            "route_id=${route.routeId}, dest='$destination', totalSteps=${route.steps.size}, totalDist=${route.distanceMeters}m, initialInstruction='$instruction'"
        )

        return NavigationGuidance(
            eventType = GuidanceEventType.INITIAL,
            instruction = instruction,
            distanceToNextStep = dist,
            remainingDistanceMeters = remaining,
            currentStepIndex = 0,
            totalSteps = route.steps.size,
            destinationName = destination
        )
    }

    fun updateLocation(currentLat: Double, currentLng: Double, accuracy: Float = 5.0f): NavigationGuidance? {
        val route = activeRoute ?: return null
        if (!isNavigating || route.steps.isEmpty()) return null

        val lastStep = route.steps.last()
        val distToDestination = haversineDistanceMeters(
            currentLat, currentLng,
            lastStep.endLatitude, lastStep.endLongitude
        )
        val remainingDist = calculateRemainingDistance(currentLat, currentLng)

        // 1. Arrival Check (requires proximity to final destination AND progressing to later steps)
        val isNearFinalStep = currentStepIndex >= (route.steps.size - 2).coerceAtLeast(0)
        val effectiveArrivalThreshold = max(ARRIVAL_THRESHOLD_METERS, min(accuracy.toDouble(), 25.0))
        if (distToDestination <= effectiveArrivalThreshold && isNearFinalStep) {
            isNavigating = false
            isArrived = true
            Log.i("ARRIVAL", "destination='$destinationName', finalDistance=${distToDestination.toInt()}m, threshold=${effectiveArrivalThreshold.toInt()}m, accuracy=${accuracy}m")
            return NavigationGuidance(
                eventType = GuidanceEventType.ARRIVED,
                instruction = "You have arrived at $destinationName.",
                distanceToNextStep = 0.0,
                remainingDistanceMeters = 0.0,
                currentStepIndex = route.steps.size - 1,
                totalSteps = route.steps.size,
                destinationName = destinationName
            )
        }

        // 2. Off-Route Check with GPS Accuracy Scaling & Confirmation
        // If GPS accuracy is weak (>50m), suppress false off-route declarations to prevent spurious rerouting
        val effectiveOffRouteThreshold = BASE_OFF_ROUTE_THRESHOLD_METERS + min(accuracy.toDouble(), 30.0)
        val (isDeviated, distFromRoute) = if (accuracy > 50.0f) {
            Log.d(TAG, "GPS_ACCURACY_WEAK_SUPPRESSING_OFF_ROUTE: accuracy=${accuracy}m")
            Pair(false, 0.0)
        } else {
            checkOffRouteWithDistance(currentLat, currentLng, effectiveOffRouteThreshold)
        }

        if (isDeviated) {
            consecutiveOffRouteCount++
            Log.w(
                "OFF_ROUTE_CHECK",
                "distance_from_route=${distFromRoute.toInt()}m, gps_accuracy=${accuracy}m, effective_threshold=${effectiveOffRouteThreshold.toInt()}m, confirmation_count=$consecutiveOffRouteCount/$OFF_ROUTE_CONSECUTIVE_CONFIRMATIONS"
            )
            if (consecutiveOffRouteCount >= OFF_ROUTE_CONSECUTIVE_CONFIRMATIONS) {
                Log.w("OFF_ROUTE", "lat=$currentLat, lng=$currentLng, accuracy=${accuracy}m, remaining=${remainingDist.toInt()}m")
                return NavigationGuidance(
                    eventType = GuidanceEventType.OFF_ROUTE,
                    instruction = "You appear to be off route. Returning to suggested path...",
                    distanceToNextStep = remainingDist,
                    remainingDistanceMeters = remainingDist,
                    currentStepIndex = currentStepIndex,
                    totalSteps = route.steps.size,
                    destinationName = destinationName
                )
            }
        } else {
            if (consecutiveOffRouteCount > 0) {
                Log.d("OFF_ROUTE_CHECK", "Cleared off-route suspicion: distance_from_route=${distFromRoute.toInt()}m, effective_threshold=${effectiveOffRouteThreshold.toInt()}m")
            }
            consecutiveOffRouteCount = 0
        }

        if (currentStepIndex >= route.steps.size) return null

        val step = route.steps[currentStepIndex]
        val distToEndOfStep = haversineDistanceMeters(
            currentLat, currentLng,
            step.endLatitude, step.endLongitude
        )

        // 3. Step Progression Check (transitioning to next step)
        if (currentStepIndex < route.steps.size - 1) {
            val nextStep = route.steps[currentStepIndex + 1]
            val distToNextStart = haversineDistanceMeters(
                currentLat, currentLng,
                nextStep.startLatitude, nextStep.startLongitude
            )

            if (distToEndOfStep <= TURN_NOW_THRESHOLD_METERS || distToNextStart <= TURN_NOW_THRESHOLD_METERS) {
                currentStepIndex++
                announcedTurnNowSteps.add(currentStepIndex - 1)
                val newStep = route.steps[currentStepIndex]
                val nextInstruction = cleanInstruction(newStep.instruction)
                Log.d(TAG, "NAVIGATOR_STEP_ADVANCED: step=$currentStepIndex/${route.steps.size}, nextInstruction='$nextInstruction'")
                return NavigationGuidance(
                    eventType = GuidanceEventType.TURN_NOW,
                    instruction = "Turn now: $nextInstruction",
                    distanceToNextStep = distToEndOfStep,
                    remainingDistanceMeters = remainingDist,
                    currentStepIndex = currentStepIndex,
                    totalSteps = route.steps.size,
                    destinationName = destinationName
                )
            }
        }

        // 4. Turn Now Trigger (within threshold of step intersection)
        if (distToEndOfStep <= TURN_NOW_THRESHOLD_METERS && !announcedTurnNowSteps.contains(currentStepIndex)) {
            announcedTurnNowSteps.add(currentStepIndex)
            val nextStepIndex = currentStepIndex + 1
            val nextInstruction = if (nextStepIndex < route.steps.size) {
                cleanInstruction(route.steps[nextStepIndex].instruction)
            } else {
                "Continue to $destinationName"
            }
            Log.d(TAG, "NAVIGATOR_EVENT: TURN_NOW step=$currentStepIndex/${route.steps.size}, nextInstruction='$nextInstruction'")
            return NavigationGuidance(
                eventType = GuidanceEventType.TURN_NOW,
                instruction = "Turn now: $nextInstruction",
                distanceToNextStep = distToEndOfStep,
                remainingDistanceMeters = remainingDist,
                currentStepIndex = currentStepIndex,
                totalSteps = route.steps.size,
                destinationName = destinationName
            )
        }

        // 5. Approach Warning (within 30 metres of upcoming turn)
        if (distToEndOfStep <= APPROACH_THRESHOLD_METERS && !announcedApproachSteps.contains(currentStepIndex)) {
            announcedApproachSteps.add(currentStepIndex)
            val nextStepIndex = currentStepIndex + 1
            val nextInstruction = if (nextStepIndex < route.steps.size) {
                cleanInstruction(route.steps[nextStepIndex].instruction)
            } else {
                "approaching $destinationName"
            }
            val roundedDist = (round(distToEndOfStep / 5.0) * 5.0).toInt().coerceAtLeast(5)
            Log.d(TAG, "NAVIGATOR_EVENT: APPROACH_WARNING dist=${roundedDist}m, nextInstruction='$nextInstruction'")
            return NavigationGuidance(
                eventType = GuidanceEventType.APPROACH_WARNING,
                instruction = "In $roundedDist meters, $nextInstruction",
                distanceToNextStep = distToEndOfStep,
                remainingDistanceMeters = remainingDist,
                currentStepIndex = currentStepIndex,
                totalSteps = route.steps.size,
                destinationName = destinationName
            )
        }

        // 6. Normal Progress On Track
        val normalInstruction = cleanInstruction(step.instruction)
        Log.i("NAVIGATION_UPDATE", "step=${currentStepIndex + 1}/${route.steps.size}, event=ON_TRACK, distToStepEnd=${distToEndOfStep.toInt()}m, remainingTotal=${remainingDist.toInt()}m, instruction='$normalInstruction'")
        return NavigationGuidance(
            eventType = GuidanceEventType.ON_TRACK,
            instruction = normalInstruction,
            distanceToNextStep = distToEndOfStep,
            remainingDistanceMeters = remainingDist,
            currentStepIndex = currentStepIndex,
            totalSteps = route.steps.size,
            destinationName = destinationName
        )
    }

    private fun checkOffRouteWithDistance(lat: Double, lng: Double, thresholdMeters: Double): Pair<Boolean, Double> {
        val route = activeRoute ?: return Pair(false, 0.0)
        val steps = route.steps
        if (steps.isEmpty()) return Pair(false, 0.0)

        var minDistance = Double.MAX_VALUE
        val minIdx = max(0, currentStepIndex - 1)
        val maxIdx = min(steps.size - 1, currentStepIndex + 2)

        for (i in minIdx..maxIdx) {
            val step = steps[i]
            val d = pointToSegmentDistanceMeters(
                lat, lng,
                step.startLatitude, step.startLongitude,
                step.endLatitude, step.endLongitude
            )
            if (d < minDistance) {
                minDistance = d
            }
        }

        val isOff = minDistance > thresholdMeters
        return Pair(isOff, minDistance)
    }

    fun calculateRemainingDistance(currentLat: Double, currentLng: Double): Double {
        val route = activeRoute ?: return 0.0
        val steps = route.steps
        if (currentStepIndex >= steps.size) return 0.0

        val currStep = steps[currentStepIndex]
        var total = haversineDistanceMeters(currentLat, currentLng, currStep.endLatitude, currStep.endLongitude)
        for (i in (currentStepIndex + 1) until steps.size) {
            total += steps[i].distanceMeters
        }
        return total
    }

    fun stopNavigation() {
        Log.i("NAVIGATION_STOP", "Navigation stopped, resetting navigator state")
        isNavigating = false
        isArrived = false
        activeRoute = null
        currentStepIndex = 0
        consecutiveOffRouteCount = 0
        announcedApproachSteps.clear()
        announcedTurnNowSteps.clear()
    }

    fun getActiveRoute(): Route? = activeRoute
    fun isNavigating(): Boolean = isNavigating
    fun isArrived(): Boolean = isArrived
    fun getCurrentStepIndex(): Int = currentStepIndex
}

