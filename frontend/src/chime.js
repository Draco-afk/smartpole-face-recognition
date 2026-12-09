// Alert sounds made with the Web Audio API, so there is no sound file to load.
// Browsers keep audio muted until the person touches the page: unlockAudio() runs on that first touch.
let ctx;

function context() {
  ctx = ctx || new (window.AudioContext || window.webkitAudioContext)();
  return ctx;
}

/** Create or resume the shared AudioContext; call it from a tap or click. */
export function unlockAudio() {
  try {
    const c = context();
    if (c.state === "suspended") c.resume();
  } catch { /* no Web Audio in this browser */ }
}

/** Blacklist: four hard square-wave beeps. VIP: two soft rising tones. */
export function chime(category) {
  try {
    const c = context();
    const notes = category === "blacklist" ? [880, 660, 880, 660] : [660, 990];
    notes.forEach((f, i) => {
      const o = c.createOscillator();
      const g = c.createGain();
      o.frequency.value = f;
      o.type = category === "blacklist" ? "square" : "sine";
      const t = c.currentTime + i * 0.18;
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(0.12, t + 0.02);
      g.gain.exponentialRampToValueAtTime(0.0001, t + 0.16);
      o.connect(g).connect(c.destination);
      o.start(t);
      o.stop(t + 0.17);
    });
  } catch { /* audio not allowed yet */ }
}

/** Shake the phone. Chrome refuses (and logs an error) until the person has touched the page once. */
export function vibrate(pattern) {
  if (navigator.userActivation && !navigator.userActivation.hasBeenActive) return;
  navigator.vibrate?.(pattern);
}
