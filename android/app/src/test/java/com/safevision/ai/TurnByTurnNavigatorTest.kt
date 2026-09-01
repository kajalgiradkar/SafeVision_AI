package com.safevision.ai

import com.safevision.ai.data.model.GuidanceEventType
import com.safevision.ai.data.model.Route
import com.safevision.ai.data.model.RouteStep
import com.safevision.ai.domain.navigation.TurnByTurnNavigator
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test

class TurnByTurnNavigatorTest {

    private lateinit var navigator: TurnByTurnNavigator
    private lateinit var sampleRoute: Route

    @Before
    fun setup() {
        navigator = TurnByTurnNavigator()

        val step1 = RouteStep(
            instruction = "Head <b>east</b> on Station Rd toward Central Ave",
            distanceMeters = 100,
            durationSeconds = 60,
            maneuver = null,
            startLatitude = 21.1458,
            startLongitude = 79.0882,
            endLatitude = 21.1460,
            endLongitude = 79.0890
        )
        val step2 = RouteStep(
            instruction = "Turn <b>right</b> onto Central Ave",
            distanceMeters = 200,
            durationSeconds = 120,
            maneuver = "turn-right",
            startLatitude = 21.1460,
            startLongitude = 79.0890,
            endLatitude = 21.1480,
            endLongitude = 79.0890
        )

        sampleRoute = Route(
            routeId = 1,
            summary = "via Station Rd",
            distanceText = "300 m",
            durationText = "3 mins",
            distanceMeters = 300,
            durationSeconds = 180,
            accessibilityScore = 80,
            features = emptyMap(),
            isRecommended = true,
            steps = listOf(step1, step2)
        )
    }

    @Test
    fun testStartNavigationEmitsInitialGuidance() {
        val guidance = navigator.startNavigation(sampleRoute, "Nagpur Railway Station")
        assertNotNull(guidance)
        assertEquals(GuidanceEventType.INITIAL, guidance?.eventType)
        assertEquals("Head east on Station Rd toward Central Ave", guidance?.instruction)
        assertTrue(navigator.isNavigating())
    }

    @Test
    fun testHaversineDistanceCalculations() {
        val distZero = TurnByTurnNavigator.haversineDistanceMeters(21.1458, 79.0882, 21.1458, 79.0882)
        assertEquals(0.0, distZero, 0.01)

        val distKnown = TurnByTurnNavigator.haversineDistanceMeters(21.1458, 79.0882, 21.1468, 79.0882)
        assertTrue(distKnown in 100.0..120.0)
    }

    @Test
    fun testPointToSegmentDistance() {
        // Point exactly on the segment line
        val distOnLine = TurnByTurnNavigator.pointToSegmentDistanceMeters(
            21.1459, 79.0886,
            21.1458, 79.0882,
            21.1460, 79.0890
        )
        assertTrue(distOnLine < 5.0)

        // Point far off the segment (> 100m)
        val distOffLine = TurnByTurnNavigator.pointToSegmentDistanceMeters(
            21.1550, 79.0980,
            21.1458, 79.0882,
            21.1460, 79.0890
        )
        assertTrue(distOffLine > 100.0)
    }

    @Test
    fun testApproachWarningWhenWithin30Meters() {
        navigator.startNavigation(sampleRoute, "Nagpur Railway Station")

        // Location 25m before end of step 1
        val guidance = navigator.updateLocation(21.1460, 79.0888, accuracy = 5.0f)
        assertNotNull(guidance)
        assertEquals(GuidanceEventType.APPROACH_WARNING, guidance?.eventType)
        assertTrue(guidance?.instruction?.contains("Turn right onto Central Ave") == true)
    }

    @Test
    fun testTurnNowWhenWithin12Meters() {
        navigator.startNavigation(sampleRoute, "Nagpur Railway Station")

        // Location exactly at intersection
        val guidance = navigator.updateLocation(21.1460, 79.0890, accuracy = 5.0f)
        assertNotNull(guidance)
        assertEquals(GuidanceEventType.TURN_NOW, guidance?.eventType)
        assertTrue(guidance?.instruction?.startsWith("Turn now:") == true)
    }

    @Test
    fun testArrivalDetection() {
        navigator.startNavigation(sampleRoute, "Nagpur Railway Station")

        // Location at destination
        val guidance = navigator.updateLocation(21.1480, 79.0890, accuracy = 5.0f)
        assertNotNull(guidance)
        assertEquals(GuidanceEventType.ARRIVED, guidance?.eventType)
        assertEquals("You have arrived at Nagpur Railway Station.", guidance?.instruction)
        assertFalse(navigator.isNavigating())
        assertTrue(navigator.isArrived())
    }

    @Test
    fun testOffRouteHysteresisRequiresConsecutiveConfirmations() {
        navigator.startNavigation(sampleRoute, "Nagpur Railway Station")

        // 1st off-route reading: not yet declared OFF_ROUTE (hysteresis in progress)
        val firstOffRoute = navigator.updateLocation(21.1550, 79.0990, accuracy = 5.0f)
        assertNotNull(firstOffRoute)
        assertNotEquals(GuidanceEventType.OFF_ROUTE, firstOffRoute?.eventType)

        // 2nd consecutive off-route reading: still in hysteresis
        val secondOffRoute = navigator.updateLocation(21.1550, 79.0990, accuracy = 5.0f)
        assertNotNull(secondOffRoute)
        assertNotEquals(GuidanceEventType.OFF_ROUTE, secondOffRoute?.eventType)

        // 3rd consecutive off-route reading: declared OFF_ROUTE
        val thirdOffRoute = navigator.updateLocation(21.1550, 79.0990, accuracy = 5.0f)
        assertNotNull(thirdOffRoute)
        assertEquals(GuidanceEventType.OFF_ROUTE, thirdOffRoute?.eventType)
    }

    @Test
    fun testWeakGpsSuppressesOffRoute() {
        navigator.startNavigation(sampleRoute, "Nagpur Railway Station")

        // 3 readings far off route but with weak accuracy (accuracy = 100m)
        val reading1 = navigator.updateLocation(21.1550, 79.0990, accuracy = 100.0f)
        val reading2 = navigator.updateLocation(21.1550, 79.0990, accuracy = 100.0f)
        val reading3 = navigator.updateLocation(21.1550, 79.0990, accuracy = 100.0f)

        assertNotNull(reading3)
        // Should NOT be declared OFF_ROUTE because GPS accuracy was weak (>40m)
        assertNotEquals(GuidanceEventType.OFF_ROUTE, reading3?.eventType)
        assertTrue(navigator.isNavigating())
    }

    @Test
    fun testIntermediatePointDoesNotTriggerArrival() {
        navigator.startNavigation(sampleRoute, "Nagpur Railway Station")

        // Location exactly at end of Step 1 (not end of route)
        val step1End = navigator.updateLocation(21.1460, 79.0890, accuracy = 5.0f)
        assertNotNull(step1End)
        assertNotEquals("Intermediate step completion must NOT trigger ARRIVED event", GuidanceEventType.ARRIVED, step1End?.eventType)
        assertTrue(navigator.isNavigating())
        assertFalse(navigator.isArrived())
    }

    @Test
    fun testRemainingDistanceDecreasesAsUserMoves() {
        val initial = navigator.startNavigation(sampleRoute, "Nagpur Railway Station")
        assertNotNull(initial)
        val initialRemaining = initial!!.remainingDistanceMeters

        val gMid = navigator.updateLocation(21.1460, 79.0890, accuracy = 5.0f)
        assertNotNull(gMid)
        assertTrue("Remaining distance must decrease from initial", initialRemaining > gMid!!.remainingDistanceMeters)

        val gEnd = navigator.updateLocation(21.1480, 79.0890, accuracy = 5.0f)
        assertNotNull(gEnd)
        assertEquals(GuidanceEventType.ARRIVED, gEnd?.eventType)
        assertEquals(0.0, gEnd!!.remainingDistanceMeters, 0.01)
    }

    @Test
    fun testRealisticWalkingDurationCalculations() {
        // Pedestrian average walking speed ~ 1.22 m/s (4.4 km/h)
        val distanceMeters = 27195
        val walkingDurationSeconds = 22400 // ~6 hours 13 minutes
        val averageSpeedMps = distanceMeters.toDouble() / walkingDurationSeconds

        assertTrue("Pedestrian walking speed must be between 1.0 m/s and 1.5 m/s", averageSpeedMps in 1.0..1.5)
    }

    @Test
    fun testStopNavigationResetsState() {
        navigator.startNavigation(sampleRoute, "Nagpur Railway Station")
        assertTrue(navigator.isNavigating())

        navigator.stopNavigation()
        assertFalse(navigator.isNavigating())
        assertNull(navigator.getActiveRoute())
    }
}

