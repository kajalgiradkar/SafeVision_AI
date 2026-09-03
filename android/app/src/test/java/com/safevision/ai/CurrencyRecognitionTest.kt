package com.safevision.ai

import com.safevision.ai.data.model.AppLanguage
import com.safevision.ai.domain.currency.*
import org.junit.Assert.*
import org.junit.Test

class CurrencyRecognitionTest {

    // ─── 1. Denomination Enum & Properties ───────────────────────────────────

    @Test
    fun testAllIndianCurrencyDenominationsSupported() {
        val notes = CurrencyDenomination.values().filter { it.isNote() }
        assertEquals(6, notes.size)
        assertTrue(notes.contains(CurrencyDenomination.INR_500_NOTE))
        assertTrue(notes.contains(CurrencyDenomination.INR_200_NOTE))
        assertTrue(notes.contains(CurrencyDenomination.INR_100_NOTE))
        assertTrue(notes.contains(CurrencyDenomination.INR_50_NOTE))
        assertTrue(notes.contains(CurrencyDenomination.INR_20_NOTE))
        assertTrue(notes.contains(CurrencyDenomination.INR_10_NOTE))

        val coins = CurrencyDenomination.values().filter { it.isCoin() }
        assertEquals(5, coins.size)
        assertTrue(coins.contains(CurrencyDenomination.INR_20_COIN))
        assertTrue(coins.contains(CurrencyDenomination.INR_10_COIN))
        assertTrue(coins.contains(CurrencyDenomination.INR_5_COIN))
        assertTrue(coins.contains(CurrencyDenomination.INR_2_COIN))
        assertTrue(coins.contains(CurrencyDenomination.INR_1_COIN))

        assertEquals(CurrencyType.UNKNOWN, CurrencyDenomination.UNKNOWN.type)
        assertFalse(CurrencyDenomination.UNKNOWN.isRecognized())
    }

    @Test
    fun testMultilingualSpokenAnnouncements() {
        val note50 = CurrencyDenomination.INR_50_NOTE
        assertEquals("Indian currency. Fifty Rupees Note.", note50.getSpokenAnnouncement(AppLanguage.ENGLISH))
        assertEquals("भारतीय मुद्रा। पचास रुपये का नोट।", note50.getSpokenAnnouncement(AppLanguage.HINDI))
        assertEquals("भारतीय चलन. पन्नास रुपयांची नोट.", note50.getSpokenAnnouncement(AppLanguage.MARATHI))

        val coin5 = CurrencyDenomination.INR_5_COIN
        assertEquals("Indian currency. Five Rupees Coin.", coin5.getSpokenAnnouncement(AppLanguage.ENGLISH))
        assertEquals("भारतीय मुद्रा। पाँच रुपये का सिक्का।", coin5.getSpokenAnnouncement(AppLanguage.HINDI))
        assertEquals("भारतीय चलन. पाच रुपयांचे नाणे.", coin5.getSpokenAnnouncement(AppLanguage.MARATHI))
    }

    // ─── 2. All 6 Banknotes (₹10, ₹20, ₹50, ₹100, ₹200, ₹500) ────────────────

    @Test
    fun testNote50ClassificationFluorescentBlueAndOcr() {
        // ₹50 Note: Fluorescent Blue (Hue ~ 185°, Sat ~ 0.55) + OCR "50"
        val cyanColor = ColorSignature(hue = 185f, saturation = 0.55f, brightness = 0.75f)
        val result = CurrencyDetector.classifySignals(
            colorSig = cyanColor,
            rawOcrText = "RESERVE BANK OF INDIA 50 FIFTY RUPEES",
            aspectRatio = 2.1f,
            isCircular = false
        )

        assertEquals(CurrencyDenomination.INR_50_NOTE, result.denomination)
        assertEquals(CurrencyType.NOTE, result.type)
        assertTrue("₹50 Note should have high confidence (>=0.85)", result.confidence >= 0.85f)
        assertEquals(CurrencyConfidenceTier.HIGH, result.getConfidenceTier())
    }

    @Test
    fun testNote500ClassificationStoneGrey() {
        val stoneGrey = ColorSignature(hue = 130f, saturation = 0.15f, brightness = 0.60f)
        val result = CurrencyDetector.classifySignals(
            colorSig = stoneGrey,
            rawOcrText = "RESERVE BANK OF INDIA 500 GUARANTEED BY CENTRAL GOVERNMENT",
            aspectRatio = 2.2f,
            isCircular = false
        )
        assertEquals(CurrencyDenomination.INR_500_NOTE, result.denomination)
        assertTrue(result.confidence >= 0.85f)
    }

    @Test
    fun testNote200ClassificationBrightOrange() {
        val brightOrange = ColorSignature(hue = 32f, saturation = 0.75f, brightness = 0.85f)
        val result = CurrencyDetector.classifySignals(
            colorSig = brightOrange,
            rawOcrText = "BHARATIYA RESERVE BANK 200 RUPEES",
            aspectRatio = 2.1f,
            isCircular = false
        )
        assertEquals(CurrencyDenomination.INR_200_NOTE, result.denomination)
        assertTrue(result.confidence >= 0.85f)
    }

    @Test
    fun testNote100ClassificationLavender() {
        val lavender = ColorSignature(hue = 250f, saturation = 0.35f, brightness = 0.65f)
        val result = CurrencyDetector.classifySignals(
            colorSig = lavender,
            rawOcrText = "RESERVE BANK OF INDIA 100 RUPEES",
            aspectRatio = 2.1f,
            isCircular = false
        )
        assertEquals(CurrencyDenomination.INR_100_NOTE, result.denomination)
        assertTrue(result.confidence >= 0.85f)
    }

    @Test
    fun testNote20ClassificationGreenishYellow() {
        val greenishYellow = ColorSignature(hue = 68f, saturation = 0.60f, brightness = 0.75f)
        val result = CurrencyDetector.classifySignals(
            colorSig = greenishYellow,
            rawOcrText = "RESERVE BANK OF INDIA 20",
            aspectRatio = 2.0f,
            isCircular = false
        )
        assertEquals(CurrencyDenomination.INR_20_NOTE, result.denomination)
        assertTrue(result.confidence >= 0.85f)
    }

    @Test
    fun testNote10ClassificationChocolateBrown() {
        val chocolateBrown = ColorSignature(hue = 22f, saturation = 0.55f, brightness = 0.45f)
        val result = CurrencyDetector.classifySignals(
            colorSig = chocolateBrown,
            rawOcrText = "RESERVE BANK OF INDIA 10",
            aspectRatio = 2.0f,
            isCircular = false
        )
        assertEquals(CurrencyDenomination.INR_10_NOTE, result.denomination)
        assertTrue(result.confidence >= 0.85f)
    }

    // ─── 3. All 5 Coins (₹1, ₹2, ₹5, ₹10, ₹20) ───────────────────────────────

    @Test
    fun testCoinClassification1And2Steel() {
        val steelColor = ColorSignature(hue = 0f, saturation = 0.05f, brightness = 0.65f)
        val result1 = CurrencyDetector.classifySignals(
            colorSig = steelColor,
            rawOcrText = "INDIA 1 RUPEE भारत",
            aspectRatio = 1.0f,
            isCircular = true
        )
        assertEquals(CurrencyDenomination.INR_1_COIN, result1.denomination)
        assertEquals(CurrencyType.COIN, result1.type)

        val result2 = CurrencyDetector.classifySignals(
            colorSig = steelColor,
            rawOcrText = "INDIA 2 RUPEES भारत",
            aspectRatio = 1.0f,
            isCircular = true
        )
        assertEquals(CurrencyDenomination.INR_2_COIN, result2.denomination)
        assertEquals(CurrencyType.COIN, result2.type)
    }

    @Test
    fun testCoinClassification5GoldenBrass() {
        val goldenBrass = ColorSignature(hue = 44f, saturation = 0.50f, brightness = 0.70f)
        val result5 = CurrencyDetector.classifySignals(
            colorSig = goldenBrass,
            rawOcrText = "INDIA 5 RUPEES",
            aspectRatio = 1.0f,
            isCircular = true
        )
        assertEquals(CurrencyDenomination.INR_5_COIN, result5.denomination)
        assertEquals(CurrencyType.COIN, result5.type)
        assertTrue(result5.confidence >= 0.85f)
    }

    @Test
    fun testCoinClassification10And20BiMetallic() {
        val coinColor = ColorSignature(hue = 40f, saturation = 0.30f, brightness = 0.65f)
        val result10 = CurrencyDetector.classifySignals(
            colorSig = coinColor,
            rawOcrText = "INDIA 10 RUPEES भारत",
            aspectRatio = 1.0f,
            isCircular = true
        )
        assertEquals(CurrencyDenomination.INR_10_COIN, result10.denomination)
        assertEquals(CurrencyType.COIN, result10.type)

        val result20 = CurrencyDetector.classifySignals(
            colorSig = coinColor,
            rawOcrText = "INDIA 20 RUPEES",
            aspectRatio = 1.0f,
            isCircular = true
        )
        assertEquals(CurrencyDenomination.INR_20_COIN, result20.denomination)
        assertEquals(CurrencyType.COIN, result20.type)
    }

    // ─── 4. Discrimination: Note vs Coin (₹10 & ₹20) ─────────────────────────

    @Test
    fun testNote10VsCoin10Discrimination() {
        val brownNoteColor = ColorSignature(hue = 22f, saturation = 0.50f, brightness = 0.45f)
        val noteResult = CurrencyDetector.classifySignals(
            colorSig = brownNoteColor,
            rawOcrText = "10 RUPEES",
            aspectRatio = 2.1f,
            isCircular = false
        )
        assertEquals(CurrencyDenomination.INR_10_NOTE, noteResult.denomination)
        assertEquals(CurrencyType.NOTE, noteResult.type)

        val coinColor = ColorSignature(hue = 40f, saturation = 0.30f, brightness = 0.65f)
        val coinResult = CurrencyDetector.classifySignals(
            colorSig = coinColor,
            rawOcrText = "10 RUPEES",
            aspectRatio = 1.0f,
            isCircular = true
        )
        assertEquals(CurrencyDenomination.INR_10_COIN, coinResult.denomination)
        assertEquals(CurrencyType.COIN, coinResult.type)
    }

    @Test
    fun testNote20VsCoin20Discrimination() {
        val yellowNoteColor = ColorSignature(hue = 68f, saturation = 0.55f, brightness = 0.70f)
        val noteResult = CurrencyDetector.classifySignals(
            colorSig = yellowNoteColor,
            rawOcrText = "20 RUPEES",
            aspectRatio = 2.0f,
            isCircular = false
        )
        assertEquals(CurrencyDenomination.INR_20_NOTE, noteResult.denomination)
        assertEquals(CurrencyType.NOTE, noteResult.type)

        val coinColor = ColorSignature(hue = 40f, saturation = 0.30f, brightness = 0.65f)
        val coinResult = CurrencyDetector.classifySignals(
            colorSig = coinColor,
            rawOcrText = "20 RUPEES",
            aspectRatio = 1.0f,
            isCircular = true
        )
        assertEquals(CurrencyDenomination.INR_20_COIN, coinResult.denomination)
        assertEquals(CurrencyType.COIN, coinResult.type)
    }

    // ─── 5. Realistic Camera Conditions: Rotated, Partial, Folded, Glare, Low Light ──

    @Test
    fun testNote50DevanagariNumeralsRecognized() {
        val cyanColor = ColorSignature(hue = 185f, saturation = 0.45f, brightness = 0.70f)
        val result = CurrencyDetector.classifySignals(
            colorSig = cyanColor,
            rawOcrText = "भारतीय रिजर्व बैंक ५० पचास रुपये",
            aspectRatio = 1.8f,
            isCircular = false
        )
        assertEquals(CurrencyDenomination.INR_50_NOTE, result.denomination)
        assertTrue(result.confidence >= 0.85f)
    }

    @Test
    fun testNote50VisualFallbackWhenOcrUnavailable() {
        // Only strong Fluorescent Blue visual color without readable OCR
        val strongCyan = ColorSignature(hue = 188f, saturation = 0.65f, brightness = 0.75f)
        val result = CurrencyDetector.classifySignals(
            colorSig = strongCyan,
            rawOcrText = "",
            aspectRatio = 2.1f,
            isCircular = false
        )
        assertEquals(CurrencyDenomination.INR_50_NOTE, result.denomination)
        assertTrue("Visual color should provide MEDIUM confidence (0.70-0.84)", result.confidence in 0.70f..0.84f)
        assertEquals(CurrencyConfidenceTier.MEDIUM, result.getConfidenceTier())
    }

    @Test
    fun testConflictingSignalsPenalized() {
        // Bright orange image, but OCR text has "500"
        val brightOrange = ColorSignature(hue = 32f, saturation = 0.75f, brightness = 0.85f)
        val result = CurrencyDetector.classifySignals(
            colorSig = brightOrange,
            rawOcrText = "500",
            aspectRatio = 2.1f,
            isCircular = false
        )
        assertTrue("Conflicting OCR and color must have confidence < 0.70", result.confidence < 0.70f)
    }

    @Test
    fun testNoteNeverIdentifiedByNumberAlone() {
        // A piece of plain paper with "100" printed on it without lavender color or RBI keywords
        val whitePaper = ColorSignature(hue = 0f, saturation = 0.02f, brightness = 0.90f)
        val result = CurrencyDetector.classifySignals(
            colorSig = whitePaper,
            rawOcrText = "100",
            aspectRatio = 1.0f,
            isCircular = false
        )
        // Must NOT be recognized as ₹100 note
        assertFalse("Number alone without color or RBI keywords must not be recognized", result.denomination.isRecognized())
        assertEquals(CurrencyDenomination.UNKNOWN, result.denomination)
        assertTrue(result.confidence < 0.60f)
    }

    @Test
    fun testYearsAndSerialNumbersFiltered() {
        val neutralColor = ColorSignature(hue = 100f, saturation = 0.10f, brightness = 0.50f)
        val result = CurrencyDetector.classifySignals(
            colorSig = neutralColor,
            rawOcrText = "YEAR 2024 SERIAL 9928312 PIN 440001",
            aspectRatio = 2.0f,
            isCircular = false
        )
        assertEquals(CurrencyDenomination.UNKNOWN, result.denomination)
    }

    @Test
    fun testQualityAssessmentDetectsDarknessAndGlare() {
        val dark = CurrencyPreprocessor.assessQualityMetrics(avgLum = 15.0f, blurScore = 15.0f)
        assertFalse(dark.isUsable)
        assertEquals("More light is needed.", dark.guidance)

        val glare = CurrencyPreprocessor.assessQualityMetrics(avgLum = 250.0f, blurScore = 15.0f)
        assertFalse(glare.isUsable)
        assertEquals("Reduce glare on currency.", glare.guidance)

        val blurry = CurrencyPreprocessor.assessQualityMetrics(avgLum = 100.0f, blurScore = 5.0f)
        assertFalse(blurry.isUsable)
        assertEquals("Hold the note steady.", blurry.guidance)
    }

    // ─── 6. Temporal Filtering & Speech Cooldown ─────────────────────────────

    @Test
    fun testTemporalFilterRequiresMultipleObservations() {
        val filter = CurrencyTemporalFilter(windowSize = 5, minObservationsRequired = 2, minConfidenceThreshold = 0.65f)

        val frame1 = CurrencyResult(
            denomination = CurrencyDenomination.INR_50_NOTE,
            type = CurrencyType.NOTE,
            confidence = 0.88f,
            timestamp = System.currentTimeMillis()
        )

        val (res1, willSpeak1) = filter.processFrame(frame1)
        assertFalse("Single frame must not be confirmed", res1.isStable)
        assertFalse("Single frame must not trigger speech", willSpeak1)

        val frame2 = frame1.copy(timestamp = System.currentTimeMillis() + 100)
        val (res2, willSpeak2) = filter.processFrame(frame2)
        assertTrue("Two consistent frames must be confirmed", res2.isStable)
        assertTrue("Newly confirmed denomination must trigger speech", willSpeak2)
    }

    @Test
    fun testTemporalFilterSuppressesDuplicateSpeechWithinCooldown() {
        val filter = CurrencyTemporalFilter(
            windowSize = 5,
            minObservationsRequired = 2,
            minConfidenceThreshold = 0.65f,
            speechCooldownMs = 3000L
        )

        val now = System.currentTimeMillis()
        val frame50 = CurrencyResult(
            denomination = CurrencyDenomination.INR_50_NOTE,
            type = CurrencyType.NOTE,
            confidence = 0.90f,
            timestamp = now
        )

        filter.processFrame(frame50)
        val (_, willSpeakFirst) = filter.processFrame(frame50.copy(timestamp = now + 100))
        assertTrue("First confirmation should speak", willSpeakFirst)

        val (_, willSpeakDup) = filter.processFrame(frame50.copy(timestamp = now + 600))
        assertFalse("Duplicate speech within cooldown must be suppressed", willSpeakDup)

        val frame20 = CurrencyResult(
            denomination = CurrencyDenomination.INR_20_NOTE,
            type = CurrencyType.NOTE,
            confidence = 0.92f,
            timestamp = now + 800
        )
        filter.processFrame(frame20)
        val (_, willSpeakNewDenom) = filter.processFrame(frame20.copy(timestamp = now + 900))
        assertTrue("Changed denomination must speak immediately", willSpeakNewDenom)
    }
}
