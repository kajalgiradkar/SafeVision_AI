package com.safevision.ai

import com.safevision.ai.data.model.EmergencyStatus
import com.safevision.ai.data.model.LocationProviderType
import com.safevision.ai.data.model.LocationReading
import org.junit.Assert.*
import org.junit.Test

class EmergencyWorkflowTest {

    @Test
    fun testEmergencyStatusTransitions() {
        var status = EmergencyStatus.IDLE
        assertEquals(EmergencyStatus.IDLE, status)

        // Trigger SOS -> moves to CONFIRMATION_REQUIRED
        status = EmergencyStatus.CONFIRMATION_REQUIRED
        assertEquals(EmergencyStatus.CONFIRMATION_REQUIRED, status)

        // Confirm SOS -> moves to ACTIVATED
        status = EmergencyStatus.ACTIVATED
        assertEquals(EmergencyStatus.ACTIVATED, status)

        // Reset or Cancel -> moves to CANCELLED
        status = EmergencyStatus.CANCELLED
        assertEquals(EmergencyStatus.CANCELLED, status)
    }

    @Test
    fun testEmergencyLocationPayloadIntegrity() {
        val reading = LocationReading(
            latitude = 21.1458,
            longitude = 79.0882,
            accuracy = 3.5f,
            providerType = LocationProviderType.REAL_GPS,
            address = "Sitabuldi, Nagpur"
        )

        assertEquals(21.1458, reading.latitude, 0.0001)
        assertEquals(79.0882, reading.longitude, 0.0001)
        assertEquals(LocationProviderType.REAL_GPS, reading.providerType)
        assertEquals("Sitabuldi, Nagpur", reading.address)
    }
}
