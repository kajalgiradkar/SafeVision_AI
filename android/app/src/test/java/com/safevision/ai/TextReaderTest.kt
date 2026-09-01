package com.safevision.ai

import com.safevision.ai.domain.textreader.*
import org.junit.Assert.*
import org.junit.Test

class TextReaderTest {

    @Test
    fun testDevanagariDigitNormalization() {
        val hindiDigits = "कमरा नंबर २०४, मूल्य ₹५००"
        val normalized = TextProcessor.normalizeDevanagariDigits(hindiDigits)
        assertEquals("कमरा नंबर 204, मूल्य ₹500", normalized)
    }

    @Test
    fun testFirstValidOcrSpokenImmediatelyWithoutMultiFrameWaiting() {
        val consensus = TextTemporalConsensus()
        val result = consensus.addFrameObservation("SafeVision AI", emptyList(), ReadingMode.FULL_TEXT)
        assertTrue("First valid OCR frame must be eligible to speak immediately", result.shouldSpeak)
        assertEquals("SafeVision AI", result.speechDelta)
        assertEquals("SafeVision AI", result.readingResult.fullText)
    }

    @Test
    fun testProgressiveReadingTokenDelta() {
        val consensus = TextTemporalConsensus()

        // Frame 1: Sees "RESERVE BANK"
        val res1 = consensus.addFrameObservation("RESERVE BANK", emptyList(), ReadingMode.FULL_TEXT)
        assertTrue(res1.shouldSpeak)
        assertEquals("RESERVE BANK", res1.speechDelta)

        // Frame 2: Identical text -> SILENCE
        val res2 = consensus.addFrameObservation("RESERVE BANK", emptyList(), ReadingMode.FULL_TEXT)
        assertFalse("Identical repeated text must remain silent", res2.shouldSpeak)
        assertEquals("", res2.speechDelta ?: "")

        // Frame 3: Extends to "RESERVE BANK OF INDIA" -> Speaks only delta "OF INDIA"
        val res3 = consensus.addFrameObservation("RESERVE BANK OF INDIA", emptyList(), ReadingMode.FULL_TEXT)
        assertTrue("Newly discovered words must be spoken", res3.shouldSpeak)
        assertEquals("OF INDIA", res3.speechDelta)
    }

    @Test
    fun testImmediateNumberRecognitionWithoutConsensusDelay() {
        val consensus = TextTemporalConsensus()
        val num500 = ExtractedNumberItem(raw = "₹500", normalized = "500", category = NumberCategory.PRICE, spokenText = "500 rupees")

        val res = consensus.addFrameObservation("Price ₹500", listOf(num500), ReadingMode.NUMBERS_ONLY)
        assertTrue(res.shouldSpeak)
        assertEquals("500 rupees", res.speechDelta)

        // Same number next frame -> SILENT
        val res2 = consensus.addFrameObservation("Price ₹500", listOf(num500), ReadingMode.NUMBERS_ONLY)
        assertFalse("Already spoken number must not repeat", res2.shouldSpeak)
    }

    @Test
    fun testAllRequiredNumberFormats() {
        // 1. Plain 500
        val text500 = "Token 500"
        val nums500 = TextProcessor.extractNumbers(text500)
        assertTrue(nums500.any { it.normalized == "500" || it.normalized == "TOKEN 500" })
        assertFalse("500 must never be truncated to 50", nums500.any { it.normalized == "50" })

        // 2. Plain 204
        val text204 = "Number 204"
        val nums204 = TextProcessor.extractNumbers(text204)
        assertTrue(nums204.any { it.normalized == "204" })
        assertFalse("204 must never be truncated to 20", nums204.any { it.normalized == "20" })

        // 3. Indian Phone 9876543210
        val textPhone = "Call 9876543210"
        val numsPhone = TextProcessor.extractNumbers(textPhone)
        val phone = numsPhone.firstOrNull { it.category == NumberCategory.PHONE_NUMBER }
        assertNotNull(phone)
        assertEquals("9876543210", phone?.normalized)
        assertEquals("Phone number: 9 8 7 6 5 4 3 2 1 0", phone?.spokenText)

        // 4. ₹500
        val textRupee = "Price is ₹500"
        val numsRupee = TextProcessor.extractNumbers(textRupee)
        val rupee = numsRupee.firstOrNull { it.category == NumberCategory.PRICE }
        assertNotNull(rupee)
        assertEquals("500", rupee?.normalized)
        assertEquals("500 rupees", rupee?.spokenText)

        // 5. 12.50
        val textDecimal = "Amount 12.50"
        val numsDecimal = TextProcessor.extractNumbers(textDecimal)
        val dec = numsDecimal.firstOrNull { it.category == NumberCategory.DECIMAL }
        assertNotNull(dec)
        assertEquals("12.50", dec?.normalized)
        assertEquals("12 point 50", dec?.spokenText)

        // 6. Room 204
        val textRoom = "Room 204"
        val numsRoom = TextProcessor.extractNumbers(textRoom)
        val room = numsRoom.firstOrNull { it.category == NumberCategory.ROOM_NUMBER }
        assertNotNull(room)
        assertEquals("ROOM 204", room?.normalized)
        assertEquals("ROOM 204", room?.spokenText)
    }

    @Test
    fun testSpatialReadingOrderSorting() {
        val block1 = TextBlockItem("Top Left Header", TextBoundingBox(left = 0.1f, top = 0.1f))
        val block2 = TextBlockItem("Top Right Page 1", TextBoundingBox(left = 0.8f, top = 0.11f))
        val block3 = TextBlockItem("Second Line Body", TextBoundingBox(left = 0.15f, top = 0.35f))
        val block4 = TextBlockItem("Bottom Footer", TextBoundingBox(left = 0.1f, top = 0.85f))

        val unsorted = listOf(block4, block2, block1, block3)
        val sorted = TextProcessor.sortBlocksInReadingOrder(unsorted)

        assertEquals("Top Left Header", sorted[0].text)
        assertEquals("Top Right Page 1", sorted[1].text)
        assertEquals("Second Line Body", sorted[2].text)
        assertEquals("Bottom Footer", sorted[3].text)
    }

    @Test
    fun testGarbageTextFilteringVsValidShortTokens() {
        val consensus = TextTemporalConsensus()
        assertTrue("Garbage ||||| must have low score", consensus.scoreTextQuality("|||||||") < 0.30f)
        assertTrue("Garbage ..... must have low score", consensus.scoreTextQuality("......") < 0.30f)
        assertTrue("Garbage lllll must have low score", consensus.scoreTextQuality("lllllll") < 0.30f)

        assertTrue("Valid STOP must have high score", consensus.scoreTextQuality("STOP") >= 0.80f)
        assertTrue("Valid EXIT must have high score", consensus.scoreTextQuality("EXIT") >= 0.80f)
        assertTrue("Valid ₹50 must have high score", consensus.scoreTextQuality("₹50") >= 0.80f)
        assertTrue("Valid 204 must have high score", consensus.scoreTextQuality("204") >= 0.80f)
    }
}
