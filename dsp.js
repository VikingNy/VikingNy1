/*
 * Belt Tuner – signal processing.
 * Works in the browser (window.BeltDSP) and in Node (module.exports) for tests.
 */
(function (root) {
  'use strict';

  /** In-place iterative radix-2 FFT. re/im length must be a power of two. */
  function fft(re, im) {
    const n = re.length;
    for (let i = 1, j = 0; i < n; i++) {
      let bit = n >> 1;
      for (; j & bit; bit >>= 1) j ^= bit;
      j ^= bit;
      if (i < j) {
        let t = re[i]; re[i] = re[j]; re[j] = t;
        t = im[i]; im[i] = im[j]; im[j] = t;
      }
    }
    for (let len = 2; len <= n; len <<= 1) {
      const ang = -2 * Math.PI / len;
      const wr = Math.cos(ang), wi = Math.sin(ang);
      const half = len >> 1;
      for (let i = 0; i < n; i += len) {
        let cr = 1, ci = 0;
        for (let k = 0; k < half; k++) {
          const a = i + k, b = a + half;
          const xr = re[b] * cr - im[b] * ci;
          const xi = re[b] * ci + im[b] * cr;
          re[b] = re[a] - xr; im[b] = im[a] - xi;
          re[a] += xr; im[a] += xi;
          const ncr = cr * wr - ci * wi;
          ci = cr * wi + ci * wr;
          cr = ncr;
        }
      }
    }
  }

  /**
   * Magnitude spectrum of a segment: DC removed, Hann window, zero-padded to nfft.
   * Returns Float32Array of length nfft/2 (bin k = k * sampleRate / nfft Hz).
   */
  function spectrum(samples, nfft) {
    const len = Math.min(samples.length, nfft);
    const re = new Float64Array(nfft);
    const im = new Float64Array(nfft);
    let mean = 0;
    for (let i = 0; i < len; i++) mean += samples[i];
    mean /= len || 1;
    for (let i = 0; i < len; i++) {
      const w = 0.5 - 0.5 * Math.cos(2 * Math.PI * i / (len - 1));
      re[i] = (samples[i] - mean) * w;
    }
    fft(re, im);
    const half = nfft >> 1;
    const mag = new Float32Array(half);
    for (let k = 0; k < half; k++) mag[k] = Math.hypot(re[k], im[k]);
    return mag;
  }

  function median(arr) {
    if (!arr.length) return NaN;
    const s = Array.from(arr).sort((a, b) => a - b);
    const m = s.length >> 1;
    return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
  }

  function maxNear(mag, k, radius) {
    let best = 0, bestK = -1;
    const lo = Math.max(1, Math.floor(k - radius));
    const hi = Math.min(mag.length - 2, Math.ceil(k + radius));
    for (let i = lo; i <= hi; i++) if (mag[i] > best) { best = mag[i]; bestK = i; }
    return { mag: best, k: bestK };
  }

  /**
   * Find the fundamental frequency of a plucked belt.
   * opts: sampleRate, fMin, fMax, nfft (default 65536), noise (spectrum to subtract, same nfft)
   * Returns { freq, snrDb, harmonics, mag, binHz } or null when nothing usable was found.
   */
  function analyzePluck(samples, opts) {
    const sr = opts.sampleRate;
    const nfft = opts.nfft || 65536;
    const fMin = opts.fMin || 40;
    const fMax = opts.fMax || 400;
    const raw = spectrum(samples, nfft);
    const mag = new Float32Array(raw.length);
    const noise = opts.noise && opts.noise.length === raw.length ? opts.noise : null;
    for (let k = 0; k < raw.length; k++) {
      mag[k] = noise ? Math.max(0, raw[k] - 1.5 * noise[k]) : raw[k];
    }
    const binHz = sr / nfft;
    const kMin = Math.max(2, Math.ceil(fMin / binHz));
    const kMax = Math.min(mag.length - 3, Math.floor(fMax / binHz));
    if (kMax <= kMin) return null;

    let bandMax = 0;
    for (let k = kMin; k <= kMax; k++) if (mag[k] > bandMax) bandMax = mag[k];
    if (bandMax <= 0) return null;

    // Candidates: local maxima in band with meaningful energy at the fundamental itself.
    let best = null;
    for (let k = kMin; k <= kMax; k++) {
      const m = mag[k];
      if (m < 0.12 * bandMax || m < mag[k - 1] || m < mag[k + 1]) continue;
      let score = m, found = 1;
      for (let h = 2; h <= 6; h++) {
        const hk = k * h;
        if (hk >= mag.length - 2) break;
        // allow ~1.5 % inharmonicity (belt stiffness) and at least 2 bins
        const r = Math.max(2, hk * 0.015);
        const p = maxNear(mag, hk, r);
        score += p.mag / h;
        if (p.mag > 0.1 * m) found++;
      }
      if (!best || score > best.score) best = { k, score, found };
    }
    if (!best) return null;

    // Parabolic interpolation on log magnitude for sub-bin accuracy.
    const k = best.k;
    const a = Math.log(mag[k - 1] + 1e-12), b = Math.log(mag[k] + 1e-12), c = Math.log(mag[k + 1] + 1e-12);
    const den = a - 2 * b + c;
    const delta = den !== 0 ? Math.max(-0.5, Math.min(0.5, 0.5 * (a - c) / den)) : 0;
    const freq = (k + delta) * binHz;

    // SNR: peak vs. median of the raw band (before noise subtraction).
    const band = raw.subarray(kMin, kMax + 1);
    const floor = median(band) || 1e-12;
    const snrDb = 20 * Math.log10(raw[k] / floor);

    return { freq, snrDb, harmonics: best.found, mag, binHz };
  }

  /** String equation: T = mu * (2 L f)^2. span in metres, mu in kg/m, result in N. */
  function tensionN(freq, spanM, muKgPerM) {
    return muKgPerM * Math.pow(2 * spanM * freq, 2);
  }

  /** Same tension on a different span length: f scales with 1/L. */
  function targetForSpan(refFreq, refSpanMm, spanMm) {
    return refFreq * refSpanMm / spanMm;
  }

  const api = { fft, spectrum, analyzePluck, median, tensionN, targetForSpan };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.BeltDSP = api;
})(typeof self !== 'undefined' ? self : this);
