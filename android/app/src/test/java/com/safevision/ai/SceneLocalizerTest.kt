package com.safevision.ai

import com.safevision.ai.data.model.AppLanguage
import com.safevision.ai.data.model.DetectedObject
import com.safevision.ai.data.model.SceneAnalysisResponse
import com.safevision.ai.domain.scene.SceneLocalizer
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class SceneLocalizerTest {

    @Test
    fun testEmptyDetectionsAnnounceClearPath() {
        val emptyAnalysis = SceneAnalysisResponse(
            caption = "",
            objects = emptyList(),
            warnings = emptyList(),
            finalDescription = ""
        )

        val hindi = SceneLocalizer.buildAnnouncement(emptyAnalysis, AppLanguage.HINDI)
        assertEquals("सामने का रास्ता साफ है।", hindi)

        val marathi = SceneLocalizer.buildAnnouncement(emptyAnalysis, AppLanguage.MARATHI)
        assertEquals("समोरील रस्ता मोकळा आहे.", marathi)

        val english = SceneLocalizer.buildAnnouncement(emptyAnalysis, AppLanguage.ENGLISH)
        assertEquals("Path ahead appears clear.", english)
    }

    @Test
    fun testObstacleAndHazardInHindi() {
        val analysis = SceneAnalysisResponse(
            caption = "",
            objects = listOf(
                DetectedObject(name = "motorcycle", direction = "ahead", distance = "very close", hazard = true),
                DetectedObject(name = "chair", direction = "right", distance = "close", hazard = false)
            ),
            warnings = emptyList(),
            finalDescription = ""
        )

        val hindi = SceneLocalizer.buildAnnouncement(analysis, AppLanguage.HINDI)
        assertTrue("Expected Hindi to contain चेतावनी", hindi.contains("चेतावनी"))
        assertTrue("Expected Hindi to contain मोटरसाइकिल", hindi.contains("मोटरसाइकिल"))
        assertTrue("Expected Hindi to contain कुर्सी", hindi.contains("कुर्सी"))
        assertTrue("Expected Hindi to contain दाहिनी ओर", hindi.contains("दाहिनी ओर"))

        val marathi = SceneLocalizer.buildAnnouncement(analysis, AppLanguage.MARATHI)
        assertTrue("Expected Marathi to contain धोका", marathi.contains("धोका"))
        assertTrue("Expected Marathi to contain मोटारसायकल", marathi.contains("मोटारसायकल"))
        assertTrue("Expected Marathi to contain खुर्ची", marathi.contains("खुर्ची"))
    }

    @Test
    fun testObjectNamesMapping() {
        assertEquals("व्यक्ति", SceneLocalizer.localizeObjectName("person", AppLanguage.HINDI))
        assertEquals("कार", SceneLocalizer.localizeObjectName("car", AppLanguage.HINDI))
        assertEquals("मोबाइल", SceneLocalizer.localizeObjectName("cell phone", AppLanguage.HINDI))
        assertEquals("सीढ़ियाँ", SceneLocalizer.localizeObjectName("stairs", AppLanguage.HINDI))
        assertEquals("व्यक्ती", SceneLocalizer.localizeObjectName("person", AppLanguage.MARATHI))
        assertEquals("गाडी", SceneLocalizer.localizeObjectName("car", AppLanguage.MARATHI))
    }
}
