const particleLayer = document.querySelector('.particle-layer');

function createParticles() {
  if (!particleLayer) return;

  const count = 10;
  for (let i = 0; i < count; i += 1) {
    const particle = document.createElement('span');
    particle.className = 'particle';
    particle.style.left = `${Math.random() * 100}%`;
    particle.style.top = `${Math.random() * 100}%`;
    particle.style.animationDelay = `${Math.random() * 3}s`;
    particleLayer.appendChild(particle);
  }
}

function playStartupChime() {
  if (!window.AudioContext && !window.webkitAudioContext) return;

  const AudioCtx = window.AudioContext || window.webkitAudioContext;
  const ctx = new AudioCtx();
  const now = ctx.currentTime;

  const oscillator = ctx.createOscillator();
  const gain = ctx.createGain();

  oscillator.type = 'sine';
  oscillator.frequency.setValueAtTime(660, now);
  oscillator.frequency.exponentialRampToValueAtTime(880, now + 0.15);
  oscillator.frequency.exponentialRampToValueAtTime(1040, now + 0.3);

  oscillator.connect(gain);
  gain.connect(ctx.destination);

  gain.gain.setValueAtTime(0.0001, now);
  gain.gain.exponentialRampToValueAtTime(0.04, now + 0.05);
  gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.35);

  oscillator.start(now);
  oscillator.stop(now + 0.35);

  ctx.resume().catch(() => {});
}

function initSplash() {
  createParticles();
  playStartupChime();
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initSplash);
} else {
  initSplash();
}
