const message = 'Welcome to SafeVision AI. SafeVision AI is ready to help you. Voice guidance is active.';

function speakWelcome() {
  if ('speechSynthesis' in window) {
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(message);
    utterance.lang = 'en-US';
    utterance.rate = 1.0;
    utterance.pitch = 1.1;
    utterance.volume = 1;
    window.speechSynthesis.speak(utterance);
  }
}

window.addEventListener('load', () => {
  speakWelcome();
});
