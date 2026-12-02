/* Belt Tuner – UI, audio capture and pluck detection. */
(function () {
  'use strict';
  const DSP = window.BeltDSP;
  const $ = (id) => document.getElementById(id);

  // ---------- i18n ----------
  const T = {
    pl: {
      subtitle: 'VZ-Bot 330 · pasek GT2 6 mm',
      start: '🎤 Włącz mikrofon', stop: '■ Zatrzymaj',
      left: 'Lewy pasek', right: 'Prawy pasek', settings: 'Ustawienia',
      clearBelt: 'Wyczyść aktywny', save: 'Zapisz do historii', history: 'Historia',
      howTo: 'Jak mierzyć?',
      howToItems: [
        'Wyłącz silniki i wentylatory drukarki (lub ustaw je na minimum). W pobliżu powinno być cicho.',
        'Zmierz odcinek paska, który będzie drgał (np. między kołami pasowymi), i wpisz go w ustawieniach. Domyślnie 150 mm → cel 130 Hz.',
        'Naciśnij „Włącz mikrofon” i zezwól na dostęp. Przez pierwsze 2 sekundy nic nie rób – aplikacja uczy się szumu tła.',
        'Wybierz pasek (Lewy / Prawy), zbliż mikrofon telefonu na 2–5 cm do środka odcinka i szarpnij pasek palcem jak strunę gitary.',
        'Zrób 3–5 szarpnięć. Wynikiem jest mediana – pojedynczy zły pomiar usuniesz, dotykając go na liście.',
        'Powtórz dla drugiego paska. Najważniejsze, żeby oba paski miały tę samą częstotliwość (różnica w kolorze zielonym).'
      ],
      readings: (b) => `Pomiary – ${b}`, noReadings: 'Brak pomiarów. Szarpnij pasek.',
      tapToRemove: 'dotknij, aby usunąć',
      statusOff: 'Mikrofon wyłączony.',
      statusCalib: 'Uczę się szumu tła… nie dotykaj paska.',
      statusListen: (b) => `Słucham – szarpnij <b>${b.toLowerCase()}</b>.`,
      statusGot: (f) => `Zmierzono ${f} Hz`,
      weak: 'Za słaby lub niewyraźny dźwięk – szarpnij mocniej, bliżej mikrofonu.',
      outOfBand: 'Nie znaleziono tonu w zakresie – sprawdź zakres częstotliwości w ustawieniach.',
      micError: 'Brak dostępu do mikrofonu. Strona musi być otwarta przez HTTPS i mieć zgodę na mikrofon.',
      tighten: '▲ Dokręć', loosen: '▼ Popuść', inRange: '✓ OK',
      target: 'cel', spread: 'rozrzut', n: 'n',
      cmpNeed: 'Zmierz oba paski, aby je porównać.',
      cmpOk: 'Paski wyrównane.',
      cmpLooser: (b) => `${b} jest luźniejszy – dokręć go lub popuść drugi.`,
      diffLabel: 'różnica L–P',
      specLegend: (lo, hi) => `Widmo ${lo}–${hi} Hz · szare: na żywo · kolor: ostatnie szarpnięcie · linia przerywana: cel`,
      saved: 'Zapisano w historii.', needBoth: 'Najpierw zmierz przynajmniej jeden pasek.',
      histEmpty: 'Brak zapisanych pomiarów.', histDate: 'Data', histL: 'L [Hz]', histR: 'P [Hz]', histDiff: 'Δ',
      refFreq: 'Częstotliwość docelowa [Hz]', refFreqHelp: 'dla odcinka wzorcowego',
      refSpan: 'Odcinek wzorcowy [mm]', refSpanHelp: 'VZ-Bot 330: 130 Hz na 150 mm',
      span: 'Twój mierzony odcinek [mm]', spanHelp: 'długość drgającego paska',
      tol: 'Tolerancja [%]', tolHelp: 'dla celu i różnicy L–P',
      mu: 'Masa paska [g/m]', muHelp: 'GT2 6 mm ≈ 7,7 g/m (do obliczeń N)',
      fMin: 'Zakres od [Hz]', fMax: 'Zakres do [Hz]',
      sens: 'Czułość', sensHelp: 'wyżej = reaguje na cichsze szarpnięcia',
      autoSwitch: 'Auto-zmiana paska po', autoSwitchHelp: 'liczba pomiarów, 0 = wyłączone',
      defaults: 'Domyślne', ok: 'Gotowe',
      targetInfo: (f, n) => `Cel dla Twojego odcinka: ${f} Hz ≈ ${n} N naciągu (szacunkowo).`,
      switched: (b) => `Przełączono na: ${b}`,
      del: 'Usuń'
    },
    en: {
      subtitle: 'VZ-Bot 330 · GT2 6 mm belt',
      start: '🎤 Start microphone', stop: '■ Stop',
      left: 'Left belt', right: 'Right belt', settings: 'Settings',
      clearBelt: 'Clear active', save: 'Save to history', history: 'History',
      howTo: 'How to measure?',
      howToItems: [
        'Turn off the printer motors and fans (or set them to minimum). Keep the surroundings quiet.',
        'Measure the belt span that will vibrate (e.g. between pulleys) and enter it in settings. Default 150 mm → target 130 Hz.',
        'Tap “Start microphone” and allow access. Do nothing for the first 2 seconds – the app learns the background noise.',
        'Select the belt (Left / Right), hold the phone microphone 2–5 cm from the middle of the span and pluck the belt like a guitar string.',
        'Pluck 3–5 times. The result is the median – remove a bad reading by tapping it in the list.',
        'Repeat for the other belt. Most important: both belts should have the same frequency (green difference).'
      ],
      readings: (b) => `Readings – ${b}`, noReadings: 'No readings yet. Pluck the belt.',
      tapToRemove: 'tap to remove',
      statusOff: 'Microphone is off.',
      statusCalib: 'Learning background noise… do not touch the belt.',
      statusListen: (b) => `Listening – pluck the <b>${b.toLowerCase()}</b>.`,
      statusGot: (f) => `Measured ${f} Hz`,
      weak: 'Sound too weak or unclear – pluck harder, closer to the microphone.',
      outOfBand: 'No tone found in range – check the frequency range in settings.',
      micError: 'No microphone access. The page must be served over HTTPS with microphone permission.',
      tighten: '▲ Tighten', loosen: '▼ Loosen', inRange: '✓ OK',
      target: 'target', spread: 'spread', n: 'n',
      cmpNeed: 'Measure both belts to compare them.',
      cmpOk: 'Belts are matched.',
      cmpLooser: (b) => `${b} is looser – tighten it or loosen the other one.`,
      diffLabel: 'L–R difference',
      specLegend: (lo, hi) => `Spectrum ${lo}–${hi} Hz · grey: live · colour: last pluck · dashed line: target`,
      saved: 'Saved to history.', needBoth: 'Measure at least one belt first.',
      histEmpty: 'No saved measurements.', histDate: 'Date', histL: 'L [Hz]', histR: 'R [Hz]', histDiff: 'Δ',
      refFreq: 'Target frequency [Hz]', refFreqHelp: 'for the reference span',
      refSpan: 'Reference span [mm]', refSpanHelp: 'VZ-Bot 330: 130 Hz at 150 mm',
      span: 'Your measured span [mm]', spanHelp: 'length of the vibrating belt',
      tol: 'Tolerance [%]', tolHelp: 'for target and L–R difference',
      mu: 'Belt mass [g/m]', muHelp: 'GT2 6 mm ≈ 7.7 g/m (for N estimate)',
      fMin: 'Range from [Hz]', fMax: 'Range to [Hz]',
      sens: 'Sensitivity', sensHelp: 'higher = reacts to quieter plucks',
      autoSwitch: 'Auto-switch belt after', autoSwitchHelp: 'number of readings, 0 = off',
      defaults: 'Defaults', ok: 'Done',
      targetInfo: (f, n) => `Target for your span: ${f} Hz ≈ ${n} N tension (estimate).`,
      switched: (b) => `Switched to: ${b}`,
      del: 'Delete'
    }
  };

  // ---------- storage ----------
  const store = {
    get(k, d) { try { const v = localStorage.getItem('beltTuner.' + k); return v ? JSON.parse(v) : d; } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem('beltTuner.' + k, JSON.stringify(v)); } catch (e) { /* ignore */ } }
  };

  const DEFAULTS = { refFreq: 130, refSpan: 150, span: 150, tol: 2, mu: 7.7, fMin: 60, fMax: 300, sens: 3, autoSwitch: 0 };
  const settings = Object.assign({}, DEFAULTS, store.get('settings', {}));
  let lang = store.get('lang', (navigator.language || 'pl').toLowerCase().startsWith('pl') ? 'pl' : 'en');
  const readings = store.get('readings', { L: [], R: [] });
  let history = store.get('history', []);
  let belt = 'L';
  const t = (k) => T[lang][k];

  // ---------- audio state ----------
  const NFFT = 65536;
  let ctx = null, stream = null, sourceNode = null, procNode = null, wakeLock = null;
  let sr = 48000, ring = null, total = 0;
  let noiseRms = 0, noiseSpec = null, noiseFrames = 0;
  let state = 'off'; // off | calib | idle | capture
  let onsetAbs = 0, refractoryUntil = 0, lastTriggerAbs = -1e9, lastNoiseUpdate = 0, calibUntil = 0;
  let lastRms = 0, lastThr = 0;
  let lastPluck = null; // {mag, binHz, freq}

  const SENS = [ // [multiplier over noise floor, absolute minimum rms]
    [14, 0.03], [9, 0.015], [6, 0.007], [4, 0.0035], [2.8, 0.0018]
  ];

  function segLen() { return Math.round(0.5 * sr); }
  function skipLen() { return Math.round(0.04 * sr); }

  function getSegment(startAbs, len) {
    const out = new Float32Array(len);
    const n = ring.length;
    for (let i = 0; i < len; i++) out[i] = ring[((startAbs + i) % n + n) % n];
    return out;
  }

  function onBlock(block) {
    const n = ring.length;
    for (let i = 0; i < block.length; i++) ring[(total + i) % n] = block[i];
    const blockStart = total;
    total += block.length;

    let s = 0;
    for (let i = 0; i < block.length; i++) s += block[i] * block[i];
    const rms = Math.sqrt(s / block.length);
    lastRms = rms;

    const [mult, absMin] = SENS[Math.max(0, Math.min(4, settings.sens - 1))];
    const thr = Math.max(noiseRms * mult, absMin);
    lastThr = thr;

    if (state === 'calib') {
      noiseRms = noiseRms ? noiseRms * 0.9 + rms * 0.1 : rms;
      if (total >= calibUntil) { updateNoiseSpectrum(true); state = 'idle'; renderStatus(); }
      return;
    }

    if (state === 'idle') {
      if (rms > thr && total > refractoryUntil) {
        state = 'capture';
        onsetAbs = blockStart;
        lastTriggerAbs = blockStart;
        return;
      }
      // learn noise only when quiet and not right after a pluck
      if (rms < thr * 0.5 && total - lastTriggerAbs > 1.5 * sr) {
        noiseRms = noiseRms * 0.97 + rms * 0.03;
        if (total - lastNoiseUpdate > sr) updateNoiseSpectrum(false);
      }
    } else if (state === 'capture') {
      if (total >= onsetAbs + skipLen() + segLen()) {
        state = 'idle';
        refractoryUntil = total + Math.round(0.35 * sr);
        analyze(getSegment(onsetAbs + skipLen(), segLen()));
      }
    }
  }

  function updateNoiseSpectrum(reset) {
    lastNoiseUpdate = total;
    const spec = DSP.spectrum(getSegment(total - segLen(), segLen()), NFFT);
    if (!noiseSpec || reset) { noiseSpec = spec; noiseFrames = 1; return; }
    const a = noiseFrames < 5 ? 1 / (noiseFrames + 1) : 0.2;
    for (let k = 0; k < spec.length; k++) noiseSpec[k] = noiseSpec[k] * (1 - a) + spec[k] * a;
    noiseFrames++;
  }

  function analyze(seg) {
    const r = DSP.analyzePluck(seg, { sampleRate: sr, fMin: settings.fMin, fMax: settings.fMax, nfft: NFFT, noise: noiseSpec });
    if (!r) { toast(t('outOfBand')); return; }
    lastPluck = r;
    if (r.snrDb < 14) { toast(t('weak')); drawSpectrum(); return; }
    const f = Math.round(r.freq * 10) / 10;
    readings[belt].push(f);
    if (readings[belt].length > 9) readings[belt].shift();
    store.set('readings', readings);
    if (navigator.vibrate) navigator.vibrate(30);
    setStatusHtml(t('statusGot')(f.toFixed(1)));
    setTimeout(renderStatus, 1500);
    if (settings.autoSwitch > 0 && readings[belt].length >= settings.autoSwitch) {
      const other = belt === 'L' ? 'R' : 'L';
      if (readings[other].length < settings.autoSwitch) {
        belt = other;
        toast(t('switched')(t(other === 'L' ? 'left' : 'right')));
      }
    }
    render();
  }

  async function start() {
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false, channelCount: 1 }
      });
    } catch (e) {
      toast(t('micError'), 6000);
      return;
    }
    const AC = window.AudioContext || window.webkitAudioContext;
    ctx = new AC();
    await ctx.resume();
    sr = ctx.sampleRate;
    ring = new Float32Array(Math.round(sr * 3));
    total = 0; noiseRms = 0; noiseSpec = null; refractoryUntil = 0; lastTriggerAbs = -1e9;
    sourceNode = ctx.createMediaStreamSource(stream);

    let ok = false;
    if (ctx.audioWorklet && window.AudioWorkletNode) {
      try {
        const code = `class Cap extends AudioWorkletProcessor{constructor(){super();this.b=new Float32Array(1024);this.n=0}
          process(i){const c=i[0]&&i[0][0];if(c){for(let k=0;k<c.length;k++){this.b[this.n++]=c[k];if(this.n===1024){this.port.postMessage(this.b);this.b=new Float32Array(1024);this.n=0}}}return true}}
          registerProcessor('cap',Cap);`;
        const url = URL.createObjectURL(new Blob([code], { type: 'application/javascript' }));
        await ctx.audioWorklet.addModule(url);
        procNode = new AudioWorkletNode(ctx, 'cap');
        procNode.port.onmessage = (e) => onBlock(e.data);
        ok = true;
      } catch (e) { ok = false; }
    }
    if (!ok) {
      procNode = ctx.createScriptProcessor(1024, 1, 1);
      procNode.onaudioprocess = (e) => {
        onBlock(new Float32Array(e.inputBuffer.getChannelData(0)));
        e.outputBuffer.getChannelData(0).fill(0);
      };
    }
    sourceNode.connect(procNode);
    procNode.connect(ctx.destination); // outputs silence; keeps the node processing

    state = 'calib';
    calibUntil = Math.round(sr * 2);
    try { if (navigator.wakeLock) wakeLock = await navigator.wakeLock.request('screen'); } catch (e) { /* ignore */ }
    render();
    requestAnimationFrame(loop);
  }

  function stop() {
    state = 'off';
    try { sourceNode && sourceNode.disconnect(); procNode && procNode.disconnect(); } catch (e) { /* ignore */ }
    if (stream) stream.getTracks().forEach((tr) => tr.stop());
    if (ctx) ctx.close();
    if (wakeLock) { wakeLock.release().catch(() => {}); wakeLock = null; }
    ctx = stream = sourceNode = procNode = null;
    render();
  }

  // ---------- drawing ----------
  let lastLive = 0, liveMag = null;
  function loop(ts) {
    if (state === 'off') { drawSpectrum(); return; }
    const level = lastThr ? Math.min(1, lastRms / (lastThr * 2)) : 0;
    $('meterFill').style.width = (level * 100).toFixed(1) + '%';
    $('meterThr').style.left = '50%';
    if (ts - lastLive > 80 && total > 16384) {
      lastLive = ts;
      liveMag = DSP.spectrum(getSegment(total - 16384, 16384), 16384);
      drawSpectrum();
    }
    requestAnimationFrame(loop);
  }

  function cssVar(n) { return getComputedStyle(document.documentElement).getPropertyValue(n).trim(); }

  function drawSpectrum() {
    const cv = $('spec');
    const dpr = window.devicePixelRatio || 1;
    const w = cv.clientWidth, h = cv.clientHeight;
    if (cv.width !== Math.round(w * dpr)) { cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); }
    const g = cv.getContext('2d');
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.clearRect(0, 0, w, h);
    const lo = settings.fMin, hi = settings.fMax;
    const x = (f) => (f - lo) / (hi - lo) * w;

    // grid
    g.strokeStyle = cssVar('--border'); g.fillStyle = cssVar('--muted'); g.lineWidth = 1;
    g.font = '11px system-ui, sans-serif';
    const step = hi - lo > 300 ? 100 : 50;
    for (let f = Math.ceil(lo / step) * step; f <= hi; f += step) {
      g.beginPath(); g.moveTo(x(f), 0); g.lineTo(x(f), h); g.stroke();
      g.fillText(String(f), x(f) + 3, h - 4);
    }

    function plot(mag, binHz, color, width) {
      const k0 = Math.floor(lo / binHz), k1 = Math.ceil(hi / binHz);
      let max = 1e-9;
      for (let k = k0; k <= k1; k++) if (mag[k] > max) max = mag[k];
      g.strokeStyle = color; g.lineWidth = width; g.beginPath();
      for (let k = k0; k <= k1; k++) {
        const y = h - 16 - (mag[k] / max) * (h - 26);
        k === k0 ? g.moveTo(x(k * binHz), y) : g.lineTo(x(k * binHz), y);
      }
      g.stroke();
    }
    if (liveMag && state !== 'off') plot(liveMag, sr / 16384, cssVar('--spec'), 1);
    if (lastPluck) plot(lastPluck.mag, lastPluck.binHz, cssVar('--spec-hi'), 1.6);

    // target line
    const tgt = targetHz();
    g.setLineDash([5, 4]); g.strokeStyle = cssVar('--ok'); g.lineWidth = 1.5;
    g.beginPath(); g.moveTo(x(tgt), 0); g.lineTo(x(tgt), h); g.stroke(); g.setLineDash([]);

    if (lastPluck) {
      g.fillStyle = cssVar('--spec-hi'); g.font = 'bold 13px system-ui, sans-serif';
      const label = lastPluck.freq.toFixed(1) + ' Hz';
      const lx = Math.min(w - g.measureText(label).width - 4, Math.max(4, x(lastPluck.freq) + 4));
      g.fillText(label, lx, 14);
    }
  }

  // ---------- rendering ----------
  function targetHz() { return DSP.targetForSpan(settings.refFreq, settings.refSpan, settings.span); }
  function beltName(b) { return t(b === 'L' ? 'left' : 'right'); }

  function beltStats(b) {
    const arr = readings[b];
    if (!arr.length) return null;
    const med = DSP.median(arr);
    const spread = arr.length > 1 ? Math.max(...arr) - Math.min(...arr) : 0;
    return { med, spread, n: arr.length };
  }

  function render() {
    document.documentElement.lang = lang;
    document.querySelectorAll('[data-i18n]').forEach((el) => { el.textContent = t(el.dataset.i18n); });
    document.querySelectorAll('[data-i18n-aria]').forEach((el) => el.setAttribute('aria-label', t(el.dataset.i18nAria)));
    $('langBtn').textContent = lang === 'pl' ? 'EN' : 'PL';
    $('startBtn').textContent = state === 'off' ? t('start') : t('stop');
    $('startBtn').classList.toggle('stop', state !== 'off');
    $('howToList').innerHTML = t('howToItems').map((s) => `<li>${s}</li>`).join('');
    $('specLegend').textContent = t('specLegend')(settings.fMin, settings.fMax);

    const tgt = targetHz();
    const tol = settings.tol / 100;
    ['L', 'R'].forEach((b) => {
      const el = $('belt' + b);
      el.classList.toggle('active', belt === b);
      const st = beltStats(b);
      const hz = el.querySelector('.hz b'), meta = el.querySelector('.meta'), hint = el.querySelector('.hint');
      if (!st) {
        hz.textContent = '—';
        meta.textContent = `${t('target')} ${tgt.toFixed(1)} Hz`;
        hint.textContent = ''; hint.className = 'hint';
        return;
      }
      hz.textContent = st.med.toFixed(1);
      const tension = DSP.tensionN(st.med, settings.span / 1000, settings.mu / 1000);
      meta.innerHTML = `≈ ${tension.toFixed(1)} N · ${t('n')}=${st.n}` +
        (st.n > 1 ? ` · ±${(st.spread / 2).toFixed(1)}` : '') + `<br>${t('target')} ${tgt.toFixed(1)} Hz`;
      const dev = (st.med - tgt) / tgt;
      let cls, txt;
      if (Math.abs(dev) <= tol) { cls = 'ok'; txt = t('inRange'); }
      else { cls = Math.abs(dev) <= 2 * tol ? 'warn' : 'bad'; txt = dev < 0 ? t('tighten') : t('loosen'); }
      hint.className = 'hint ' + cls;
      hint.textContent = `${txt} (${dev >= 0 ? '+' : ''}${(dev * 100).toFixed(1)}%)`;
    });

    // compare
    const sL = beltStats('L'), sR = beltStats('R');
    const big = $('cmpBig'), txt = $('cmpTxt');
    if (sL && sR) {
      const d = sL.med - sR.med;
      const pct = Math.abs(d) / ((sL.med + sR.med) / 2) * 100;
      big.textContent = `${d >= 0 ? '+' : ''}${d.toFixed(1)} Hz`;
      big.className = 'big ' + (pct <= settings.tol ? 'ok' : pct <= 2 * settings.tol ? 'warn' : 'bad');
      txt.innerHTML = `${t('diffLabel')}: ${pct.toFixed(1)}%<br>` +
        (pct <= settings.tol ? t('cmpOk') : t('cmpLooser')(beltName(d < 0 ? 'L' : 'R')));
    } else {
      big.textContent = '—'; big.className = 'big'; txt.textContent = t('cmpNeed');
    }

    // readings
    $('readingsTitle').textContent = t('readings')(beltName(belt));
    const chips = $('chips');
    if (!readings[belt].length) chips.innerHTML = `<span class="muted">${t('noReadings')}</span>`;
    else chips.innerHTML = readings[belt].map((f, i) =>
      `<button class="chip" data-i="${i}" title="${t('tapToRemove')}">${f.toFixed(1)} Hz ✕</button>`).join('');

    renderHistory();
    renderStatus();
    drawSpectrum();
  }

  function setStatusHtml(html) { $('status').innerHTML = html; }
  function renderStatus() {
    if (state === 'off') setStatusHtml(t('statusOff'));
    else if (state === 'calib') setStatusHtml(t('statusCalib'));
    else setStatusHtml(t('statusListen')(beltName(belt)));
  }

  function renderHistory() {
    const el = $('history');
    if (!history.length) { el.innerHTML = `<span class="muted">${t('histEmpty')}</span>`; return; }
    const fmt = (v) => (v == null ? '—' : v.toFixed(1));
    const rows = history.map((h, i) => {
      const d = new Date(h.ts);
      const ds = d.toLocaleDateString(lang === 'pl' ? 'pl-PL' : 'en-GB', { day: '2-digit', month: '2-digit' }) + ' ' +
        d.toLocaleTimeString(lang === 'pl' ? 'pl-PL' : 'en-GB', { hour: '2-digit', minute: '2-digit' });
      let diff = '—';
      if (h.L != null && h.R != null) diff = (Math.abs(h.L - h.R) / ((h.L + h.R) / 2) * 100).toFixed(1) + '%';
      return `<tr><td>${ds}</td><td>${fmt(h.L)}</td><td>${fmt(h.R)}</td><td>${diff}</td>` +
        `<td><button data-del="${i}" aria-label="${t('del')}">✕</button></td></tr>`;
    }).join('');
    el.innerHTML = `<table><thead><tr><th>${t('histDate')}</th><th>${t('histL')}</th><th>${t('histR')}</th>` +
      `<th>${t('histDiff')}</th><th></th></tr></thead><tbody>${rows}</tbody></table>`;
  }

  let toastTimer = 0;
  function toast(msg, ms = 2600) {
    const el = $('toast');
    el.textContent = msg; el.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove('show'), ms);
  }

  // ---------- settings dialog ----------
  const FIELDS = { sRefFreq: 'refFreq', sRefSpan: 'refSpan', sSpan: 'span', sTol: 'tol', sMu: 'mu', sFMin: 'fMin', sFMax: 'fMax', sSens: 'sens', sAuto: 'autoSwitch' };
  function fillSettings() {
    Object.entries(FIELDS).forEach(([id, k]) => { $(id).value = settings[k]; });
    updateTargetInfo();
  }
  function readSettings() {
    Object.entries(FIELDS).forEach(([id, k]) => {
      const v = parseFloat(String($(id).value).replace(',', '.'));
      if (isFinite(v) && v >= 0) settings[k] = v;
    });
    if (settings.fMax <= settings.fMin + 20) settings.fMax = settings.fMin + 20;
    if (settings.span <= 0) settings.span = DEFAULTS.span;
    if (settings.refSpan <= 0) settings.refSpan = DEFAULTS.refSpan;
    store.set('settings', settings);
  }
  function updateTargetInfo() {
    const s = {};
    Object.entries(FIELDS).forEach(([id, k]) => { s[k] = parseFloat(String($(id).value).replace(',', '.')) || settings[k]; });
    const f = DSP.targetForSpan(s.refFreq, s.refSpan, s.span);
    const n = DSP.tensionN(f, s.span / 1000, s.mu / 1000);
    $('targetInfo').textContent = t('targetInfo')(f.toFixed(1), n.toFixed(1));
  }

  // ---------- events ----------
  $('startBtn').addEventListener('click', () => (state === 'off' ? start() : stop()));
  $('langBtn').addEventListener('click', () => { lang = lang === 'pl' ? 'en' : 'pl'; store.set('lang', lang); render(); });
  ['L', 'R'].forEach((b) => $('belt' + b).addEventListener('click', () => { belt = b; render(); }));
  $('chips').addEventListener('click', (e) => {
    const c = e.target.closest('[data-i]');
    if (!c) return;
    readings[belt].splice(+c.dataset.i, 1);
    store.set('readings', readings);
    render();
  });
  $('clearBelt').addEventListener('click', () => { readings[belt] = []; store.set('readings', readings); render(); });
  $('saveBtn').addEventListener('click', () => {
    const sL = beltStats('L'), sR = beltStats('R');
    if (!sL && !sR) { toast(t('needBoth')); return; }
    history.unshift({ ts: Date.now(), L: sL ? +sL.med.toFixed(1) : null, R: sR ? +sR.med.toFixed(1) : null, span: settings.span });
    history = history.slice(0, 50);
    store.set('history', history);
    toast(t('saved'));
    render();
  });
  $('history').addEventListener('click', (e) => {
    const b = e.target.closest('[data-del]');
    if (!b) return;
    history.splice(+b.dataset.del, 1);
    store.set('history', history);
    render();
  });
  $('settingsBtn').addEventListener('click', () => { fillSettings(); $('settingsDlg').returnValue = ''; $('settingsDlg').showModal(); });
  $('settingsDlg').addEventListener('input', updateTargetInfo);
  $('resetSettings').addEventListener('click', (e) => {
    e.preventDefault();
    Object.entries(FIELDS).forEach(([id, k]) => { $(id).value = DEFAULTS[k]; });
    updateTargetInfo();
  });
  $('settingsDlg').addEventListener('close', () => {
    if ($('settingsDlg').returnValue === 'ok') { readSettings(); render(); }
  });
  window.addEventListener('resize', drawSpectrum);
  document.addEventListener('visibilitychange', async () => {
    if (document.visibilityState === 'visible' && state !== 'off' && navigator.wakeLock) {
      try { wakeLock = await navigator.wakeLock.request('screen'); } catch (e) { /* ignore */ }
    }
  });

  if ('serviceWorker' in navigator && location.protocol === 'https:') {
    navigator.serviceWorker.register('sw.js').catch(() => {});
  }

  render();
})();
