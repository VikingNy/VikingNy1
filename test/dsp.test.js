// Run: node test/dsp.test.js
const assert = require('assert');
const dsp = require('../dsp.js');

const SR = 48000;
let seed = 12345;
function rnd() { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff - 0.5; }

/** Synthetic belt pluck: decaying harmonic series + white noise + optional mains hum. */
function pluck(f0, { secs = 0.5, amps = [1, 0.6, 0.35, 0.2, 0.1], noise = 0.02, hum = 0, inharm = 0.002 } = {}) {
  const n = Math.round(secs * SR);
  const out = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const t = i / SR;
    let s = 0;
    amps.forEach((a, idx) => {
      const h = idx + 1;
      const f = f0 * h * Math.sqrt(1 + inharm * h * h);
      s += a * Math.exp(-t * (4 + 3 * h)) * Math.sin(2 * Math.PI * f * t + h);
    });
    if (hum) s += hum * (Math.sin(2 * Math.PI * 50 * t) + 0.5 * Math.sin(2 * Math.PI * 100 * t) + 0.3 * Math.sin(2 * Math.PI * 150 * t));
    out[i] = 0.3 * s + noise * rnd();
  }
  return out;
}

function noiseOnly(secs, hum) {
  return pluck(1, { secs, amps: [], noise: 0.02, hum });
}

const opts = { sampleRate: SR, fMin: 60, fMax: 300 };
let failures = 0;
function check(name, fn) {
  try { fn(); console.log('ok   ', name); } catch (e) { failures++; console.log('FAIL ', name, '-', e.message); }
}
function near(r, f, tol = 0.5) {
  assert(r, 'no result');
  assert(Math.abs(r.freq - f) <= tol, `expected ${f} Hz, got ${r.freq.toFixed(2)} Hz`);
}

for (const f of [75, 98.7, 130, 131.4, 165, 220, 280]) {
  check(`clean pluck ${f} Hz`, () => near(dsp.analyzePluck(pluck(f), opts), f));
}

check('weak fundamental (strong 2nd harmonic) 130 Hz', () =>
  near(dsp.analyzePluck(pluck(130, { amps: [0.4, 1, 0.5, 0.3] }), opts), 130));

check('heavy noise 130 Hz', () =>
  near(dsp.analyzePluck(pluck(130, { noise: 0.25 }), opts), 130, 0.8));

check('mains hum + noise profile subtraction 130 Hz', () => {
  const nfft = 65536;
  const noise = dsp.spectrum(noiseOnly(0.5, 0.4), nfft);
  near(dsp.analyzePluck(pluck(130, { hum: 0.4 }), { ...opts, noise }), 130);
});

check('short window (0.25 s) 130 Hz', () =>
  near(dsp.analyzePluck(pluck(130, { secs: 0.25 }), opts), 130, 0.8));

check('44.1 kHz sample rate', () => {
  // resample-free: generate at 44100 by scaling the frequency used at 48 kHz
  const r = dsp.analyzePluck(pluck(130 * 48000 / 44100), { ...opts, sampleRate: 44100 });
  near(r, 130);
});

check('silence gives low SNR', () => {
  const r = dsp.analyzePluck(noiseOnly(0.5, 0), opts);
  assert(!r || r.snrDb < 15, 'snr too high: ' + (r && r.snrDb));
});

check('tension math', () => {
  const t = dsp.tensionN(130, 0.15, 0.0077);
  assert(Math.abs(t - 11.71) < 0.05, t);
  assert(Math.abs(dsp.targetForSpan(130, 150, 200) - 97.5) < 1e-9);
});

if (failures) { console.log(`\n${failures} test(s) failed`); process.exit(1); }
console.log('\nall tests passed');
