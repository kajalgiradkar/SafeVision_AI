package com.safevision.ai

import com.safevision.ai.domain.voice.VoiceCommandParser
import com.safevision.ai.domain.voice.VoiceIntentType
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Test

class VoiceCommandParserTest {

    @Test
    fun testEnglishNavigationCommands() {
        val cmd1 = VoiceCommandParser.parse("Navigate to Nagpur Railway Station")
        assertEquals(VoiceIntentType.NAVIGATION, cmd1.intent)
        assertEquals("Nagpur Railway Station", cmd1.destination)

        val cmd2 = VoiceCommandParser.parse("Take me to Medical Square")
        assertEquals(VoiceIntentType.NAVIGATION, cmd2.intent)
        assertEquals("Medical Square", cmd2.destination)
    }

    @Test
    fun testHindiNavigationCommands() {
        val cmd1 = VoiceCommandParser.parse("मुझे नागपुर रेलवे स्टेशन लेकर चलो")
        assertEquals(VoiceIntentType.NAVIGATION, cmd1.intent)
        assertEquals("नागपुर रेलवे स्टेशन", cmd1.destination)

        val cmd2 = VoiceCommandParser.parse("नागपुर बस स्टैंड का रास्ता बताओ")
        assertEquals(VoiceIntentType.NAVIGATION, cmd2.intent)
        assertEquals("नागपुर बस स्टैंड", cmd2.destination)
    }

    @Test
    fun testMarathiNavigationCommands() {
        val cmd1 = VoiceCommandParser.parse("मला नागपूर रेल्वे स्टेशन कडे घेऊन चला")
        assertEquals(VoiceIntentType.NAVIGATION, cmd1.intent)
        assertEquals("नागपूर रेल्वे स्टेशन", cmd1.destination)
    }

    @Test
    fun testEmergencyCommands() {
        assertEquals(VoiceIntentType.EMERGENCY, VoiceCommandParser.parse("Emergency").intent)
        assertEquals(VoiceIntentType.EMERGENCY, VoiceCommandParser.parse("SOS").intent)
        assertEquals(VoiceIntentType.EMERGENCY, VoiceCommandParser.parse("मदद करो").intent)
        assertEquals(VoiceIntentType.EMERGENCY, VoiceCommandParser.parse("मदत करा").intent)
    }

    @Test
    fun testConfirmationAndCancellationCommands() {
        assertEquals(VoiceIntentType.CONFIRM, VoiceCommandParser.parse("Confirm").intent)
        assertEquals(VoiceIntentType.CONFIRM, VoiceCommandParser.parse("पुष्टि करो").intent)
        assertEquals(VoiceIntentType.CONFIRM, VoiceCommandParser.parse("हो").intent)

        assertEquals(VoiceIntentType.CANCEL, VoiceCommandParser.parse("Cancel").intent)
        assertEquals(VoiceIntentType.CANCEL, VoiceCommandParser.parse("रद्द करो").intent)
        assertEquals(VoiceIntentType.CANCEL, VoiceCommandParser.parse("नाही").intent)
    }

    @Test
    fun testStopAndRepeatCommands() {
        assertEquals(VoiceIntentType.STOP, VoiceCommandParser.parse("Stop navigation").intent)
        assertEquals(VoiceIntentType.STOP, VoiceCommandParser.parse("थांबा").intent)
        assertEquals(VoiceIntentType.STOP, VoiceCommandParser.parse("नेविगेशन बंद करो").intent)

        assertEquals(VoiceIntentType.REPEAT, VoiceCommandParser.parse("Repeat").intent)
        assertEquals(VoiceIntentType.REPEAT, VoiceCommandParser.parse("दोहराओ").intent)
        assertEquals(VoiceIntentType.REPEAT, VoiceCommandParser.parse("पुन्हा सांगा").intent)
    }

    @Test
    fun testLocationQueryCommands() {
        assertEquals(VoiceIntentType.LOCATION, VoiceCommandParser.parse("Where am I?").intent)
        assertEquals(VoiceIntentType.LOCATION, VoiceCommandParser.parse("मैं कहाँ हूँ?").intent)
        assertEquals(VoiceIntentType.LOCATION, VoiceCommandParser.parse("मी कुठे आहे?").intent)
    }

    @Test
    fun testTextReaderCommands() {
        assertEquals(VoiceIntentType.TEXT_READER, VoiceCommandParser.parse("Read text").intent)
        assertEquals(VoiceIntentType.TEXT_READER, VoiceCommandParser.parse("Read sign").intent)
        assertEquals(VoiceIntentType.TEXT_READER, VoiceCommandParser.parse("Text reader").intent)
        assertEquals(VoiceIntentType.TEXT_READER, VoiceCommandParser.parse("Read numbers").intent)
        assertEquals(VoiceIntentType.TEXT_READER, VoiceCommandParser.parse("टेक्स्ट पढ़ो").intent)
        assertEquals(VoiceIntentType.TEXT_READER, VoiceCommandParser.parse("मजकूर वाचा").intent)
    }

    @Test
    fun testCurrencyCommands() {
        assertEquals(VoiceIntentType.CURRENCY, VoiceCommandParser.parse("Count money").intent)
        assertEquals(VoiceIntentType.CURRENCY, VoiceCommandParser.parse("Recognize currency").intent)
        assertEquals(VoiceIntentType.CURRENCY, VoiceCommandParser.parse("Check note").intent)
        assertEquals(VoiceIntentType.CURRENCY, VoiceCommandParser.parse("नोट पहचानो").intent)
        assertEquals(VoiceIntentType.CURRENCY, VoiceCommandParser.parse("पैसे ओळखा").intent)
    }

    @Test
    fun testInvalidAndEmptyCommands() {
        assertEquals(VoiceIntentType.UNKNOWN, VoiceCommandParser.parse("").intent)
        assertEquals(VoiceIntentType.UNKNOWN, VoiceCommandParser.parse(null).intent)
        assertEquals(VoiceIntentType.UNKNOWN, VoiceCommandParser.parse("Abracadabra 12345 xyz").intent)
    }
}

