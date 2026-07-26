import 'package:flutter/material.dart';
import 'package:speech_to_text/speech_to_text.dart' as stt;

void main() {
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'SafeVision Navigation',
      home: const VoiceInputScreen(),
    );
  }
}

class VoiceInputScreen extends StatefulWidget {
  const VoiceInputScreen({super.key});

  @override
  State<VoiceInputScreen> createState() => _VoiceInputScreenState();
}

class _VoiceInputScreenState extends State<VoiceInputScreen> {
  final stt.SpeechToText _speech = stt.SpeechToText();
  bool _isListening = false; // _islistening tracks whether we're currently recording (true/false)
  String _recognizedText = "Press the mic to speak"; //_recognizedText stores what you said, starts with placeholder text

 void _startListening() async {
  bool available = await _speech.initialize(
    onStatus: (status) => print('STATUS: $status'),
    onError: (error) => print('ERROR: $error'),
  );
  if (available) {
    setState(() => _isListening = true);
    _speech.listen(
      onResult: (result) {
        setState(() {
          _recognizedText = result.recognizedWords;
        });
      },
    );
  } else {
    print('Speech recognition not available');
  }
}

  void _stopListening() { //_stoplistening turns off the mic and stops listening for speech
    _speech.stop(); //_speechvthe actual speech recognizer object from the package
    setState(() => _isListening = false);
  }
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Voice Navigation')),
      body: Center(
        child: Text(_recognizedText, style: const TextStyle(fontSize: 20)),
      ),
      floatingActionButton: FloatingActionButton(
        onPressed: _isListening ? _stopListening : _startListening,
        child: Icon(_isListening ? Icons.mic : Icons.mic_none),
      ),  // The floating action button is the mic button that starts and stops listening
    );
  }
}