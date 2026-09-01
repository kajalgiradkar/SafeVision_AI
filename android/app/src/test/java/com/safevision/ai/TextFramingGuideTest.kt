package com.safevision.ai

import com.safevision.ai.domain.textreader.*
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test

class TextFramingGuideTest {

    private lateinit var guide: TextFramingGuide

    @Before
    fun setUp() {
        guide = TextFramingGuide(
            horizontalMarginThreshold = 0.08f,
            horizontalMarginExitThreshold = 0.12f,
            verticalMarginThreshold = 0.08f,
            verticalMarginExitThreshold = 0.12f,
            minTextAreaRatio = 0.020f,
            maxTextAreaRatio = 0.90f,
            minGuidanceCooldownMs = 4500L,
            stallBeforeGuidanceMs = 3000L
        )
    }

    @Test
    fun test01_EntryPrompt_SpokenOnce() {
        // Frame 1: Entry
        val eval1 = guide.evaluateFrame(emptyList(), now = 1000L)
        assertEquals("Point your camera at the text.", eval1.spokenGuidance)

        // Frame 2 (2s later): Empty scene -> SILENT
        val eval2 = guide.evaluateFrame(emptyList(), now = 3000L)
        assertNull("Empty scene must remain silent", eval2.spokenGuidance)

        // Frame 3 (5s later): Still empty -> SILENT
        val eval3 = guide.evaluateFrame(emptyList(), now = 6000L)
        assertNull(eval3.spokenGuidance)
    }

    @Test
    fun test02_FramedText_IsQuietWithoutReadyAnnouncement() {
        val framed = listOf(
            TextBlockItem("SafeVision AI", TextBoundingBox(left = 0.20f, top = 0.30f, right = 0.80f, bottom = 0.60f))
        )
        val eval = guide.evaluateFrame(framed, sharpness = 10f, averageLuminance = 128f, now = 1000L)
        assertEquals(TextFramingState.READY, eval.state)
        assertNull("Framed text must be silent so OCR can read immediately without status chatter", eval.spokenGuidance)
    }

    @Test
    fun test03_ActiveReading_SuppressesAllGuidance() {
        val clippedRight = listOf(
            TextBlockItem("Text", TextBoundingBox(left = 0.30f, top = 0.40f, right = 0.98f, bottom = 0.55f))
        )
        val eval = guide.evaluateFrame(clippedRight, isActivelyReading = true, now = 5000L)
        assertEquals(TextFramingState.READING, eval.state)
        assertNull("Guidance must remain silent while actively speaking OCR", eval.spokenGuidance)
    }

    @Test
    fun test04_RecentlyReadText_SuppressesGuidance() {
        val clippedRight = listOf(
            TextBlockItem("Text", TextBoundingBox(left = 0.30f, top = 0.40f, right = 0.98f, bottom = 0.55f))
        )
        val eval = guide.evaluateFrame(clippedRight, hasRecentlyReadText = true, now = 5000L)
        assertEquals(TextFramingState.READING, eval.state)
        assertNull("Guidance must remain silent when text was recently read", eval.spokenGuidance)
    }

    @Test
    fun test05_StalledClippedRight_SpeaksShortDirectionAfterDelay() {
        val clippedRight = listOf(
            TextBlockItem("Right clipped text", TextBoundingBox(left = 0.30f, top = 0.40f, right = 0.98f, bottom = 0.55f))
        )

        // Frame 1 at t=1000ms: Clipped right, but reading just started -> SILENT
        val eval1 = guide.evaluateFrame(clippedRight, now = 1000L)
        assertEquals(TextFramingState.NEEDS_RIGHT, eval1.state)
        assertNull("Must not immediately order the user to move", eval1.spokenGuidance)

        // Frame 2 at t=2500ms (1.5s stalled) -> Still silent
        val eval2 = guide.evaluateFrame(clippedRight, now = 2500L)
        assertNull(eval2.spokenGuidance)

        // Frame 3 at t=4200ms (> 3.0s stalled) -> Speaks single short direction
        val eval3 = guide.evaluateFrame(clippedRight, now = 4200L)
        assertEquals("Move camera right.", eval3.spokenGuidance)
    }

    @Test
    fun test06_StalledClippedLeft_SpeaksMoveLeft() {
        val clippedLeft = listOf(
            TextBlockItem("Left clipped", TextBoundingBox(left = 0.01f, top = 0.40f, right = 0.60f, bottom = 0.55f))
        )
        guide.evaluateFrame(clippedLeft, now = 1000L)
        val eval = guide.evaluateFrame(clippedLeft, now = 4500L)
        assertEquals("Move camera left.", eval.spokenGuidance)
    }

    @Test
    fun test07_StalledClippedTop_SpeaksMoveUp() {
        val clippedTop = listOf(
            TextBlockItem("Header", TextBoundingBox(left = 0.20f, top = 0.01f, right = 0.80f, bottom = 0.20f))
        )
        guide.evaluateFrame(clippedTop, now = 1000L)
        val eval = guide.evaluateFrame(clippedTop, now = 4500L)
        assertEquals("Move camera up.", eval.spokenGuidance)
    }

    @Test
    fun test08_StalledClippedBottom_SpeaksMoveDown() {
        val clippedBottom = listOf(
            TextBlockItem("Footer", TextBoundingBox(left = 0.20f, top = 0.70f, right = 0.80f, bottom = 0.99f))
        )
        guide.evaluateFrame(clippedBottom, now = 1000L)
        val eval = guide.evaluateFrame(clippedBottom, now = 4500L)
        assertEquals("Move camera down.", eval.spokenGuidance)
    }

    @Test
    fun test09_SpanningOpposingBorders_SpeaksMoveBack() {
        val oversized = listOf(
            TextBlockItem("Giant document", TextBoundingBox(left = 0.02f, top = 0.02f, right = 0.98f, bottom = 0.98f))
        )
        val eval = guide.evaluateFrame(oversized, now = 1000L)
        assertEquals(TextFramingState.NEEDS_BACK, eval.state)
        assertEquals("Move camera back.", eval.spokenGuidance)
    }

    @Test
    fun test10_TinyText_SpeaksMoveCloser() {
        val tiny = listOf(
            TextBlockItem("Price", TextBoundingBox(left = 0.45f, top = 0.45f, right = 0.55f, bottom = 0.48f))
        )
        val eval = guide.evaluateFrame(tiny, now = 1000L)
        assertEquals(TextFramingState.NEEDS_CLOSER, eval.state)
        assertEquals("Move camera closer.", eval.spokenGuidance)
    }

    @Test
    fun test11_GuidanceCooldown_SuppressesFrequentRepeats() {
        val oversized = listOf(
            TextBlockItem("Doc", TextBoundingBox(left = 0.02f, top = 0.02f, right = 0.98f, bottom = 0.98f))
        )
        val eval1 = guide.evaluateFrame(oversized, now = 1000L)
        assertNotNull(eval1.spokenGuidance)

        // 2s later (< 4.5s cooldown) -> SILENT
        val eval2 = guide.evaluateFrame(oversized, now = 3000L)
        assertNull(eval2.spokenGuidance)

        // 5s later (> 4.5s cooldown) -> May repeat if stalled
        val eval3 = guide.evaluateFrame(oversized, now = 6000L)
        assertNotNull(eval3.spokenGuidance)
    }

    @Test
    fun test12_ProgressProducesSilence() {
        val clippedRight = listOf(
            TextBlockItem("Text", TextBoundingBox(left = 0.30f, top = 0.40f, right = 0.98f, bottom = 0.55f))
        )
        guide.evaluateFrame(clippedRight, now = 1000L)
        val eval1 = guide.evaluateFrame(clippedRight, now = 4200L)
        assertEquals("Move camera right.", eval1.spokenGuidance)

        // User moves phone right -> margin improves from 0.02 to 0.06
        val movingRight = listOf(
            TextBlockItem("Text", TextBoundingBox(left = 0.20f, top = 0.40f, right = 0.94f, bottom = 0.55f))
        )
        val eval2 = guide.evaluateFrame(movingRight, now = 9000L)
        assertNull("Progress must produce silence", eval2.spokenGuidance)
    }
}
