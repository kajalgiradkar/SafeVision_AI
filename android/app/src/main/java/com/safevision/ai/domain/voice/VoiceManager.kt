package com.safevision.ai.domain.voice

import android.content.Context
import android.content.Intent
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import android.util.Log
import com.safevision.ai.data.model.AppLanguage
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import java.util.Locale
import java.util.concurrent.ConcurrentLinkedQueue

enum class SpeechPriority(val level: Int) {
    EMERGENCY(1),
    OCR_RESULT(2),
    IMPORTANT_GUIDANCE(3),
    CAMERA_QUALITY(4),
    STATUS(5)
}


class VoiceManager(private val context: Context) {

    companion object {
        private const val TAG_VOICE = "SafeVision_Voice"
        private const val TAG_TTS = "SafeVision_TTS"
    }

    private var tts: TextToSpeech? = null
    private var speechRecognizer: SpeechRecognizer? = null
    private var isTtsInitialized = false
    private val pendingSpeechQueue = ConcurrentLinkedQueue<Pair<String, Boolean>>()
    private val mainHandler = Handler(Looper.getMainLooper())

    private val _isListening = MutableStateFlow(false)
    val isListening: StateFlow<Boolean> = _isListening.asStateFlow()

    private val _lastSpokenText = MutableStateFlow("")
    val lastSpokenText: StateFlow<String> = _lastSpokenText.asStateFlow()

    var onSpeechRecognized: ((String) -> Unit)? = null
    var onSpeechError: ((String) -> Unit)? = null
    var onSpeechCompleted: ((String) -> Unit)? = null

    private var currentLocale: Locale = Locale.forLanguageTag("en-IN")
    private var currentSpeechPriority: SpeechPriority = SpeechPriority.STATUS
    private var isSpeakingActive: Boolean = false
    private var activeUtterancePrefix: String = ""

    init {
        initTts()
    }

    private fun initTts() {
        tts = TextToSpeech(context) { status ->
            if (status == TextToSpeech.SUCCESS) {
                isTtsInitialized = true
                Log.d(TAG_TTS, "TTS_INITIALIZED: TextToSpeech engine ready")
                setLanguage(AppLanguage.ENGLISH)

                tts?.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                    override fun onStart(utteranceId: String?) {
                        isSpeakingActive = true
                        activeUtterancePrefix = utteranceId?.substringBefore("_") ?: ""
                        Log.d(TAG_TTS, "TTS_STARTED: utteranceId=$utteranceId, prefix=$activeUtterancePrefix")
                        if (utteranceId?.startsWith("SCENE_") == true) {
                            Log.d("SafeVision_Scene", "SCENE_TTS_STARTED: Speaking scene analysis output")
                        }
                    }

                    override fun onDone(utteranceId: String?) {
                        isSpeakingActive = false
                        activeUtterancePrefix = ""
                        Log.d(TAG_TTS, "TTS_COMPLETED: utteranceId=$utteranceId")
                        currentSpeechPriority = SpeechPriority.STATUS
                        if (utteranceId?.startsWith("SCENE_") == true) {
                            Log.d("SafeVision_Scene", "SCENE_TTS_COMPLETED: Finished speaking scene description")
                        }
                        utteranceId?.let { onSpeechCompleted?.invoke(it) }
                    }

                    @Deprecated("Deprecated in Java")
                    override fun onError(utteranceId: String?) {
                        isSpeakingActive = false
                        activeUtterancePrefix = ""
                        Log.e(TAG_TTS, "TTS_ERROR: utteranceId=$utteranceId")
                        currentSpeechPriority = SpeechPriority.STATUS
                    }

                    override fun onError(utteranceId: String?, errorCode: Int) {
                        isSpeakingActive = false
                        activeUtterancePrefix = ""
                        Log.e(TAG_TTS, "TTS_ERROR: utteranceId=$utteranceId, code=$errorCode")
                        currentSpeechPriority = SpeechPriority.STATUS
                    }
                })

                // Drain queued messages
                while (!pendingSpeechQueue.isEmpty()) {
                    val item = pendingSpeechQueue.poll()
                    if (item != null) {
                        speakInternal(item.first, item.second)
                    }
                }
            } else {
                Log.e(TAG_TTS, "TTS_INIT_FAILED: status=$status")
            }
        }
    }

    fun isTtsReady(): Boolean = isTtsInitialized
    fun isSpeaking(): Boolean = isSpeakingActive
    fun isSpeakingOcr(): Boolean = isSpeakingActive && activeUtterancePrefix.startsWith("TEXT_READER")

    fun isSpeechAvailable(): Boolean = SpeechRecognizer.isRecognitionAvailable(context)

    fun setLanguage(language: AppLanguage) {
        currentLocale = when (language) {
            AppLanguage.ENGLISH -> Locale.forLanguageTag("en-IN")
            AppLanguage.HINDI -> Locale.forLanguageTag("hi-IN")
            AppLanguage.MARATHI -> Locale.forLanguageTag("mr-IN")
        }

        if (isTtsInitialized && tts != null) {
            val result = tts?.setLanguage(currentLocale)
            if (result == TextToSpeech.LANG_MISSING_DATA || result == TextToSpeech.LANG_NOT_SUPPORTED) {
                Log.w(TAG_TTS, "Language $currentLocale not fully supported, falling back")
                if (language == AppLanguage.MARATHI) {
                    tts?.setLanguage(Locale.forLanguageTag("hi-IN"))
                } else {
                    tts?.setLanguage(Locale.US)
                }
            }
        }
    }

    fun speak(
        text: String,
        flush: Boolean = true,
        utteranceIdPrefix: String = "SPEECH",
        priority: SpeechPriority = SpeechPriority.STATUS
    ) {
        if (text.isBlank()) return
        _lastSpokenText.value = text
        Log.i(TAG_VOICE, "[STAGE 14/15] VOICE_TTS_TRIGGERED: text='$text', flush=$flush, prefix=$utteranceIdPrefix, priority=$priority")

        // If a higher priority announcement comes in (e.g. NAVIGATION_GUIDANCE over OCR_RESULT), force flush
        val effectiveFlush = flush || (priority.level < currentSpeechPriority.level)
        currentSpeechPriority = priority

        if (!isTtsInitialized || tts == null) {
            Log.d(TAG_TTS, "TTS_QUEUED_PENDING_INIT: '$text'")
            if (effectiveFlush) {
                pendingSpeechQueue.clear()
            }
            pendingSpeechQueue.add(Pair(text, effectiveFlush))
            return
        }

        speakInternal(text, effectiveFlush, utteranceIdPrefix)
    }

    private fun speakInternal(text: String, flush: Boolean, utteranceIdPrefix: String = "SPEECH") {
        val queueMode = if (flush) TextToSpeech.QUEUE_FLUSH else TextToSpeech.QUEUE_ADD
        val utteranceId = "${utteranceIdPrefix}_${System.currentTimeMillis()}"
        Log.d(TAG_TTS, "TTS_SPEAK: '$text' [mode=${if (flush) "FLUSH" else "ADD"}]")
        tts?.speak(text, queueMode, null, utteranceId)
    }

    fun stopSpeaking() {
        isSpeakingActive = false
        activeUtterancePrefix = ""
        currentSpeechPriority = SpeechPriority.STATUS
        tts?.stop()
    }




    fun startListening() {
        if (!SpeechRecognizer.isRecognitionAvailable(context)) {
            Log.w(TAG_VOICE, "Speech recognition unavailable on device")
            onSpeechError?.invoke("Speech recognition is not available on this device.")
            return
        }

        stopSpeaking()

        // Run recognizer creation and start on Main thread
        mainHandler.post {
            try {
                // Always recreate recognizer to clear any previous error/busy state
                speechRecognizer?.destroy()
                speechRecognizer = SpeechRecognizer.createSpeechRecognizer(context).apply {
                    setRecognitionListener(object : RecognitionListener {
                        override fun onReadyForSpeech(params: Bundle?) {
                            Log.d(TAG_VOICE, "VOICE_LISTENING: Ready for user speech")
                            _isListening.value = true
                        }

                        override fun onBeginningOfSpeech() {
                            Log.d(TAG_VOICE, "VOICE_SPEECH_BEGIN: Sound detected")
                        }

                        override fun onRmsChanged(rmsdB: Float) {}

                        override fun onBufferReceived(buffer: ByteArray?) {}

                        override fun onEndOfSpeech() {
                            Log.d(TAG_VOICE, "VOICE_SPEECH_END: User finished speaking")
                            _isListening.value = false
                        }

                        override fun onError(error: Int) {
                            _isListening.value = false
                            val errorMsg = when (error) {
                                SpeechRecognizer.ERROR_NO_MATCH -> "No speech recognized."
                                SpeechRecognizer.ERROR_SPEECH_TIMEOUT -> "Listening timed out."
                                SpeechRecognizer.ERROR_NETWORK -> "Network error during speech recognition."
                                SpeechRecognizer.ERROR_AUDIO -> "Audio recording error."
                                SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS -> "Microphone permission denied."
                                else -> "Speech recognition error ($error)"
                            }
                            Log.w(TAG_VOICE, "VOICE_ERROR: code=$error, msg='$errorMsg'")
                            onSpeechError?.invoke(errorMsg)
                        }

                        override fun onResults(results: Bundle?) {
                            _isListening.value = false
                            val matches = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                            if (!matches.isNullOrEmpty()) {
                                val recognized = matches[0]
                                Log.d(TAG_VOICE, "VOICE_RECOGNIZED: '$recognized'")
                                onSpeechRecognized?.invoke(recognized)
                            } else {
                                Log.w(TAG_VOICE, "VOICE_RECOGNIZED: No text parsed from results")
                            }
                        }

                        override fun onPartialResults(partialResults: Bundle?) {}
                        override fun onEvent(eventType: Int, params: Bundle?) {}
                    })
                }

                val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                    putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                    putExtra(RecognizerIntent.EXTRA_LANGUAGE, currentLocale.toLanguageTag())
                    putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE, currentLocale.toLanguageTag())
                    putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1)
                }

                speechRecognizer?.startListening(intent)
                _isListening.value = true
                Log.d(TAG_VOICE, "VOICE_LISTENING_STARTED: locale=${currentLocale.toLanguageTag()}")
            } catch (e: Exception) {
                _isListening.value = false
                Log.e(TAG_VOICE, "VOICE_START_EXCEPTION: ${e.message}")
                onSpeechError?.invoke("Could not start microphone: ${e.message}")
            }
        }
    }

    fun stopListening() {
        mainHandler.post {
            try {
                speechRecognizer?.stopListening()
            } catch (_: Exception) {}
            _isListening.value = false
            Log.d(TAG_VOICE, "VOICE_LISTENING_STOPPED")
        }
    }

    fun shutdown() {
        tts?.stop()
        tts?.shutdown()
        tts = null
        isTtsInitialized = false
        mainHandler.post {
            speechRecognizer?.destroy()
            speechRecognizer = null
        }
    }
}
