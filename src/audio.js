// Audio manager: buses, volume/mute, crossfaded procedural music and synthesized SFX.
// Real audio files can be dropped in via assets/manifest.json ("audio": { "click": "audio/click.ogg", "music:menu": "audio/menu.ogg" }).
import { clamp } from './utils.js';

const NOTE = (n) => 440 * Math.pow(2, (n - 69) / 12); // MIDI → Hz

export class AudioManager {
  constructor() {
    this.ctx = null;
    this.volume = { master: 0.8, music: 0.6, sfx: 0.8 };
    this.muted = { music: false, sfx: false };
    this.track = null;          // currently playing music track
    this.fading = new Set();    // tracks fading out
    this.buffers = new Map();   // optional decoded files
    this.manifest = {};
    this._lastHover = 0;
    this.pendingTrack = null;
  }

  get ready() { return !!this.ctx; }

  /** Must be called from a user gesture (browser autoplay policy). */
  unlock() {
    if (this.ctx) { if (this.ctx.state === 'suspended') this.ctx.resume(); return; }
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    const ctx = this.ctx = new AC();
    this.master = ctx.createGain();
    const comp = ctx.createDynamicsCompressor();
    comp.threshold.value = -14; comp.ratio.value = 3;
    this.master.connect(comp).connect(ctx.destination);
    this.musicBus = ctx.createGain(); this.musicBus.connect(this.master);
    this.sfxBus = ctx.createGain(); this.sfxBus.connect(this.master);
    this.reverb = ctx.createConvolver(); this.reverb.buffer = this._impulse(3.2, 2.4);
    this.reverbSend = ctx.createGain(); this.reverbSend.gain.value = 0.9;
    this.reverbSend.connect(this.reverb).connect(this.master);
    this.noiseBuf = this._noiseBuffer(2);
    this._applyVolumes(0);
    this._loadManifestAudio();
    if (this.pendingTrack) { const p = this.pendingTrack; this.pendingTrack = null; this.playMusic(p); }
  }

  setManifest(m) { this.manifest = m?.audio || {}; if (this.ctx) this._loadManifestAudio(); }

  async _loadManifestAudio() {
    for (const [name, path] of Object.entries(this.manifest)) {
      if (this.buffers.has(name)) continue;
      try {
        const res = await fetch(`assets/${path}`);
        if (!res.ok) continue;
        this.buffers.set(name, await this.ctx.decodeAudioData(await res.arrayBuffer()));
      } catch { /* missing/invalid asset → keep procedural fallback */ }
    }
  }

  // ------------------------------------------------------------ volume
  setVolume(kind, v) { this.volume[kind] = clamp(v, 0, 1); this._applyVolumes(); }
  setMuted(kind, m) { this.muted[kind] = !!m; this._applyVolumes(); }
  _applyVolumes(ramp = 0.15) {
    if (!this.ctx) return;
    const t = this.ctx.currentTime;
    const set = (g, v) => { g.gain.cancelScheduledValues(t); g.gain.setTargetAtTime(v, t, ramp || 0.001); };
    set(this.master, this.volume.master);
    set(this.musicBus, this.muted.music ? 0 : this.volume.music * 0.55);
    set(this.sfxBus, this.muted.sfx ? 0 : this.volume.sfx);
    set(this.reverbSend, this.muted.sfx && this.muted.music ? 0 : 0.9);
  }

  // ------------------------------------------------------------ music
  /** Crossfade to a named track. Only one track is ever audible + one fading out. */
  playMusic(name, fade = 2.5) {
    if (!this.ctx) { this.pendingTrack = name; return; }
    if (this.track?.name === name) return;
    // hard-stop anything still fading so tracks never stack
    this.fading.forEach((tr) => tr.stop(0.05));
    this.fading.clear();
    if (this.track) { const old = this.track; old.stop(fade); this.fading.add(old); setTimeout(() => this.fading.delete(old), fade * 1000 + 200); }
    this.track = name ? new MusicTrack(this, name, fade) : null;
  }

  stopMusic(fade = 1.5) { this.playMusic(null, fade); }

  // ------------------------------------------------------------ sfx
  play(name) {
    if (!this.ctx || this.ctx.state !== 'running') return;
    if (name === 'hover') { // throttle hover spam
      const now = performance.now(); if (now - this._lastHover < 45) return; this._lastHover = now;
    }
    const buf = this.buffers.get(name);
    if (buf) { const s = this.ctx.createBufferSource(); s.buffer = buf; s.connect(this.sfxBus); s.start(); return; }
    const fn = SFX[name];
    if (fn) fn(this, this.ctx.currentTime);
  }

  // ------------------------------------------------------------ synthesis primitives
  osc(type, freq, t0, dur, { gain = 0.2, attack = 0.005, decay = null, dest = this.sfxBus, detune = 0, glideTo = null, reverb = 0.2 } = {}) {
    const ctx = this.ctx;
    const o = ctx.createOscillator(); o.type = type; o.frequency.setValueAtTime(freq, t0); o.detune.value = detune;
    if (glideTo) o.frequency.exponentialRampToValueAtTime(glideTo, t0 + dur);
    const g = ctx.createGain();
    g.gain.setValueAtTime(0.0001, t0);
    g.gain.exponentialRampToValueAtTime(gain, t0 + attack);
    g.gain.exponentialRampToValueAtTime(0.0001, t0 + (decay ?? dur));
    o.connect(g).connect(dest);
    if (reverb) { const s = ctx.createGain(); s.gain.value = reverb; g.connect(s).connect(this.reverbSend); }
    o.start(t0); o.stop(t0 + (decay ?? dur) + 0.05);
    return { o, g };
  }

  noise(t0, dur, { gain = 0.2, type = 'bandpass', freq = 1000, q = 1, freqTo = null, dest = this.sfxBus, attack = 0.01, reverb = 0.15 } = {}) {
    const ctx = this.ctx;
    const s = ctx.createBufferSource(); s.buffer = this.noiseBuf; s.loop = true;
    const f = ctx.createBiquadFilter(); f.type = type; f.frequency.setValueAtTime(freq, t0); f.Q.value = q;
    if (freqTo) f.frequency.exponentialRampToValueAtTime(freqTo, t0 + dur);
    const g = ctx.createGain();
    g.gain.setValueAtTime(0.0001, t0);
    g.gain.exponentialRampToValueAtTime(gain, t0 + attack);
    g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
    s.connect(f).connect(g).connect(dest);
    if (reverb) { const r = ctx.createGain(); r.gain.value = reverb; g.connect(r).connect(this.reverbSend); }
    s.start(t0, Math.random()); s.stop(t0 + dur + 0.05);
  }

  /** Plucked string (guzheng / pipa-like). */
  pluck(freq, t0, { gain = 0.16, decay = 1.6, dest = this.musicBus, bright = 3200, reverb = 0.35 } = {}) {
    const ctx = this.ctx;
    const f = ctx.createBiquadFilter(); f.type = 'lowpass';
    f.frequency.setValueAtTime(bright, t0); f.frequency.exponentialRampToValueAtTime(Math.max(200, freq * 1.5), t0 + decay * 0.6);
    const g = ctx.createGain();
    g.gain.setValueAtTime(0.0001, t0); g.gain.exponentialRampToValueAtTime(gain, t0 + 0.004); g.gain.exponentialRampToValueAtTime(0.0001, t0 + decay);
    for (const [type, mul, lvl] of [['triangle', 1, 1], ['sawtooth', 1, 0.25], ['sine', 2, 0.35]]) {
      const o = ctx.createOscillator(); o.type = type; o.frequency.value = freq * mul;
      // tiny pitch bend at attack, characteristic of plucked zithers
      o.frequency.setValueAtTime(freq * mul * 1.012, t0); o.frequency.exponentialRampToValueAtTime(freq * mul, t0 + 0.08);
      const og = ctx.createGain(); og.gain.value = lvl;
      o.connect(og).connect(f); o.start(t0); o.stop(t0 + decay + 0.05);
    }
    f.connect(g).connect(dest);
    const r = ctx.createGain(); r.gain.value = reverb; g.connect(r).connect(this.reverbSend);
  }

  bell(freq, t0, { gain = 0.12, decay = 3, dest = this.sfxBus, reverb = 0.5 } = {}) {
    [[1, 1], [2.76, 0.45], [5.4, 0.25], [8.93, 0.12]].forEach(([r, l], i) => {
      this.osc('sine', freq * r, t0, decay / (1 + i * 0.6), { gain: gain * l, attack: 0.003, dest, reverb });
    });
  }

  drum(t0, { gain = 0.5, freq = 70, dest = this.musicBus } = {}) {
    this.osc('sine', freq, t0, 0.9, { gain, attack: 0.004, glideTo: freq * 0.55, dest, reverb: 0.25 });
    this.noise(t0, 0.18, { gain: gain * 0.25, type: 'lowpass', freq: 900, dest, reverb: 0.1, attack: 0.002 });
  }

  _noiseBuffer(sec) {
    const b = this.ctx.createBuffer(1, this.ctx.sampleRate * sec, this.ctx.sampleRate);
    const d = b.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    return b;
  }

  _impulse(sec, decay) {
    const ctx = this.ctx, len = ctx.sampleRate * sec;
    const b = ctx.createBuffer(2, len, ctx.sampleRate);
    for (let c = 0; c < 2; c++) {
      const d = b.getChannelData(c);
      for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, decay);
    }
    return b;
  }
}

// ================================================================== SFX bank
const SFX = {
  hover: (a, t) => { a.osc('sine', 2300, t, 0.06, { gain: 0.035, reverb: 0.05 }); a.osc('sine', 3450, t + 0.01, 0.05, { gain: 0.015, reverb: 0 }); },
  click: (a, t) => {
    a.osc('triangle', 520, t, 0.12, { gain: 0.22, glideTo: 180, reverb: 0.15 });
    a.noise(t, 0.05, { gain: 0.15, freq: 2400, q: 2, attack: 0.001 });
  },
  confirm: (a, t) => {
    a.pluck(NOTE(74), t, { gain: 0.18, decay: 1.2, dest: a.sfxBus });
    a.pluck(NOTE(81), t + 0.07, { gain: 0.14, decay: 1.4, dest: a.sfxBus });
    a.bell(NOTE(86), t + 0.12, { gain: 0.05, decay: 1.6 });
  },
  back: (a, t) => { a.pluck(NOTE(69), t, { gain: 0.15, decay: 0.8, dest: a.sfxBus }); a.pluck(NOTE(62), t + 0.08, { gain: 0.12, decay: 1, dest: a.sfxBus }); },
  error: (a, t) => {
    a.osc('square', 116, t, 0.35, { gain: 0.06, reverb: 0.1 });
    a.osc('square', 123, t, 0.35, { gain: 0.05, reverb: 0.1 });
    a.osc('sine', 80, t, 0.3, { gain: 0.2, glideTo: 55, reverb: 0 });
  },
  login: (a, t) => [62, 65, 67, 69, 74, 77].forEach((n, i) => a.pluck(NOTE(n + 12), t + i * 0.075, { gain: 0.12, decay: 1.8, dest: a.sfxBus })),
  server: (a, t) => { a.bell(NOTE(81), t, { gain: 0.08, decay: 1.8 }); },
  serverSelect: (a, t) => { a.bell(NOTE(74), t, { gain: 0.1, decay: 2.4 }); a.bell(NOTE(81), t + 0.12, { gain: 0.07, decay: 2.4 }); },
  switch: (a, t) => {
    a.noise(t, 0.55, { gain: 0.16, freq: 400, freqTo: 3200, q: 1.5, attack: 0.12, reverb: 0.3 });
    a.osc('sine', NOTE(86), t + 0.1, 0.8, { gain: 0.04, reverb: 0.5 });
  },
  materialize: (a, t) => {
    a.noise(t, 1.1, { gain: 0.1, freq: 600, freqTo: 6000, q: 3, attack: 0.3, reverb: 0.5 });
    [74, 81, 86, 93].forEach((n, i) => a.osc('sine', NOTE(n), t + i * 0.09, 1.4, { gain: 0.03, attack: 0.08, reverb: 0.6 }));
  },
  panel: (a, t) => a.noise(t, 0.22, { gain: 0.08, freq: 1800, freqTo: 900, q: 0.8, attack: 0.02 }),
  step: (a, t) => a.osc('triangle', 900, t, 0.05, { gain: 0.06, glideTo: 600, reverb: 0.05 }),
  gong: (a, t) => {
    [[1, 1], [1.48, 0.6], [2.03, 0.4], [2.74, 0.25], [3.6, 0.15]].forEach(([r, l]) => a.osc('sine', 82 * r, t, 5, { gain: 0.25 * l, attack: 0.01, reverb: 0.7 }));
    a.noise(t, 0.4, { gain: 0.12, type: 'lowpass', freq: 600, attack: 0.002 });
  },
  delete: (a, t) => {
    a.osc('sine', 140, t, 0.8, { gain: 0.3, glideTo: 50, reverb: 0.3 });
    a.noise(t, 0.8, { gain: 0.12, freq: 2500, freqTo: 200, q: 1, attack: 0.01, reverb: 0.4 });
  },
  type: (a, t) => a.osc('triangle', 1400 + Math.random() * 300, t, 0.03, { gain: 0.025, reverb: 0 }),
  // footsteps: filtered noise bursts, slightly randomised so repeats do not sound mechanical
  stepSand: (a, t) => a.noise(t, 0.12, { gain: 0.05 + Math.random() * 0.02, type: 'lowpass', freq: 900 + Math.random() * 300, q: 0.7, freqTo: 400, attack: 0.008, reverb: 0.02 }),
  stepGrass: (a, t) => a.noise(t, 0.09, { gain: 0.04 + Math.random() * 0.015, type: 'bandpass', freq: 2600 + Math.random() * 800, q: 0.9, attack: 0.005, reverb: 0.02 }),
  stepStone: (a, t) => { a.noise(t, 0.05, { gain: 0.05, type: 'bandpass', freq: 1500 + Math.random() * 400, q: 1.6, attack: 0.002, reverb: 0.08 }); a.osc('sine', 120 + Math.random() * 20, t, 0.06, { gain: 0.05, reverb: 0.05 }); },
  jump: (a, t) => a.noise(t, 0.18, { gain: 0.05, type: 'bandpass', freq: 700, freqTo: 1600, q: 0.8, attack: 0.01, reverb: 0.05 }),
  map: (a, t) => a.noise(t, 0.3, { gain: 0.07, freq: 2400, freqTo: 1100, q: 0.6, attack: 0.03 }),
  // combat
  target: (a, t) => a.osc('sine', 1300, t, 0.07, { gain: 0.04, glideTo: 1700, reverb: 0.05 }),
  swing: (a, t) => a.noise(t, 0.22, { gain: 0.09, type: 'bandpass', freq: 600, freqTo: 2600, q: 1.4, attack: 0.03, reverb: 0.05 }),
  bow: (a, t) => { a.osc('triangle', 220, t, 0.12, { gain: 0.08, glideTo: 90, reverb: 0.05 }); a.noise(t, 0.25, { gain: 0.05, freq: 3000, freqTo: 1200, q: 0.8, attack: 0.005, reverb: 0.05 }); },
  hit: (a, t) => { a.noise(t, 0.12, { gain: 0.16, type: 'lowpass', freq: 1400, freqTo: 300, q: 0.8, attack: 0.002, reverb: 0.08 }); a.osc('sine', 110, t, 0.12, { gain: 0.14, glideTo: 60, reverb: 0.05 }); },
  crit: (a, t) => { a.noise(t, 0.16, { gain: 0.2, type: 'lowpass', freq: 2200, freqTo: 300, q: 0.8, attack: 0.002, reverb: 0.12 }); a.osc('sine', 140, t, 0.18, { gain: 0.18, glideTo: 50, reverb: 0.05 }); a.bell(880, t + 0.01, { gain: 0.05, decay: 0.6 }); },
  miss: (a, t) => a.noise(t, 0.18, { gain: 0.05, type: 'bandpass', freq: 1800, freqTo: 900, q: 1, attack: 0.02, reverb: 0.05 }),
  hurt: (a, t) => { a.noise(t, 0.14, { gain: 0.14, type: 'lowpass', freq: 900, freqTo: 200, q: 1, attack: 0.002, reverb: 0.06 }); a.osc('sawtooth', 160, t, 0.12, { gain: 0.05, glideTo: 90, reverb: 0.05 }); },
  kill: (a, t) => { a.osc('sine', 220, t, 0.4, { gain: 0.1, glideTo: 70, reverb: 0.2 }); a.noise(t, 0.35, { gain: 0.06, type: 'lowpass', freq: 600, freqTo: 120, q: 0.7, attack: 0.01, reverb: 0.2 }); },
  coins: (a, t) => [0, 0.06, 0.11, 0.17].forEach((d, i) => a.bell(1300 + i * 150 + Math.random() * 100, t + d, { gain: 0.035, decay: 0.5, reverb: 0.15 })),
  pickup: (a, t) => { a.noise(t, 0.12, { gain: 0.06, freq: 1200, freqTo: 600, q: 0.8, attack: 0.01 }); a.pluck(NOTE(76), t + 0.05, { gain: 0.07, decay: 0.6, dest: a.sfxBus }); },
  potion: (a, t) => { for (let i = 0; i < 5; i++) a.osc('sine', 500 + Math.random() * 500, t + i * 0.05, 0.06, { gain: 0.04, glideTo: 900, reverb: 0.1 }); a.bell(NOTE(84), t + 0.25, { gain: 0.04, decay: 1 }); },
  skill: (a, t) => { a.noise(t, 0.4, { gain: 0.12, type: 'bandpass', freq: 400, freqTo: 3000, q: 1.2, attack: 0.05, reverb: 0.25 }); a.bell(NOTE(81), t + 0.05, { gain: 0.06, decay: 1.2 }); },
  levelUp: (a, t) => { [69, 73, 76, 81, 85, 88].forEach((n, i) => a.bell(NOTE(n), t + i * 0.09, { gain: 0.08, decay: 2.5 })); a.osc('sine', NOTE(45), t, 1.5, { gain: 0.08, reverb: 0.4 }); },
  death: (a, t) => { [64, 60, 57, 52].forEach((n, i) => a.pluck(NOTE(n), t + i * 0.28, { gain: 0.12, decay: 2.2, dest: a.sfxBus })); a.osc('sine', 80, t, 1.2, { gain: 0.1, glideTo: 40, reverb: 0.3 }); },
  portalOpen: (a, t) => { a.noise(t, 1.2, { gain: 0.08, freq: 300, freqTo: 2400, q: 2, attack: 0.3, reverb: 0.6 }); [62, 69, 74].forEach((n, i) => a.bell(NOTE(n + 12), t + i * 0.12, { gain: 0.05, decay: 2 })); },
  teleport: (a, t) => {
    a.noise(t, 1.6, { gain: 0.16, freq: 200, freqTo: 6000, q: 2.5, attack: 0.6, reverb: 0.8 });
    a.osc('sine', 110, t, 1.8, { gain: 0.12, glideTo: 440, attack: 0.4, reverb: 0.6 });
    [74, 78, 81, 86, 90, 93].forEach((n, i) => a.bell(NOTE(n), t + 0.6 + i * 0.07, { gain: 0.05, decay: 2.2 }));
  },
  gather: (a, t) => { for (let i = 0; i < 3; i++) a.noise(t + i * 0.16, 0.1, { gain: 0.05, type: 'bandpass', freq: 1800 + Math.random() * 900, q: 1.2, attack: 0.005, reverb: 0.05 }); },
  mine: (a, t) => { a.osc('triangle', 1800 + Math.random() * 300, t, 0.15, { gain: 0.05, glideTo: 1200, reverb: 0.2 }); a.noise(t, 0.08, { gain: 0.08, type: 'highpass', freq: 3000, attack: 0.001, reverb: 0.1 }); },
  splash: (a, t) => a.noise(t, 0.5, { gain: 0.08, type: 'lowpass', freq: 1600, freqTo: 400, q: 0.6, attack: 0.01, reverb: 0.2 }),
  chest: (a, t) => { a.osc('sawtooth', 90, t, 0.4, { gain: 0.04, glideTo: 70, reverb: 0.2 }); [76, 81, 88].forEach((n, i) => a.bell(NOTE(n), t + 0.3 + i * 0.1, { gain: 0.06, decay: 1.6 })); },
  discover: (a, t) => { [69, 74, 78, 81].forEach((n, i) => a.pluck(NOTE(n + 12), t + i * 0.1, { gain: 0.1, decay: 1.6, dest: a.sfxBus })); },
  thunder: (a, t) => { a.noise(t, 3.5, { gain: 0.35, type: 'lowpass', freq: 380, freqTo: 60, q: 0.5, attack: 0.04, reverb: 0.8 }); a.noise(t + 0.05, 0.4, { gain: 0.15, type: 'lowpass', freq: 1200, freqTo: 200, attack: 0.005, reverb: 0.5 }); },
  enterWorld: (a, t) => { a.bell(NOTE(69), t, { gain: 0.09, decay: 3 }); a.bell(NOTE(76), t + 0.2, { gain: 0.07, decay: 3 }); a.bell(NOTE(81), t + 0.4, { gain: 0.06, decay: 4 }); },
};

// ================================================================== music
const TRACKS = {
  // Menu: warm D minor pentatonic, plucked zither melody over drone and frame drums.
  menu: {
    bpm: 74, scale: [62, 65, 67, 69, 72], root: 38,
    setup(a, bus, t) {
      const pad = makePad(a, bus, [NOTE(38), NOTE(45), NOTE(50)], 'sawtooth', 700, 0.05);
      return [pad];
    },
    step(a, bus, i, t, st, beat) {
      const bar = Math.floor(i / 8), pos = i % 8;
      if (pos === 0 && bar % 2 === 0) a.drum(t, { gain: 0.35, freq: 62, dest: bus });
      if (pos === 4 && bar % 4 === 3) a.drum(t, { gain: 0.22, freq: 80, dest: bus });
      if (pos === 6 && bar % 2 === 1) a.drum(t + beat * 0.25, { gain: 0.14, freq: 95, dest: bus });
      const phraseRest = bar % 4 === 3 && pos > 4;
      if (!phraseRest && Math.random() < (pos % 2 === 0 ? 0.72 : 0.32)) {
        st.idx = clamp(st.idx + [-2, -1, -1, 1, 1, 2, 0][Math.floor(Math.random() * 7)], 0, 9);
        const n = this.scale[st.idx % 5] + 12 * Math.floor(st.idx / 5) - 12 + 12;
        a.pluck(NOTE(n), t, { gain: 0.11 + Math.random() * 0.04, decay: 1.6, dest: bus });
        if (Math.random() < 0.18) a.pluck(NOTE(n + 12), t + beat * 0.25, { gain: 0.05, decay: 1.2, dest: bus }); // grace note
      }
      if (pos === 0 && bar % 4 === 0) a.pluck(NOTE(50), t, { gain: 0.12, decay: 3, dest: bus, bright: 1200 });
    },
  },
  // Hall: slow E phrygian, bowed lead with vibrato, temple bells and drone.
  hall: {
    bpm: 54, scale: [64, 65, 69, 71, 72, 76], root: 28,
    setup(a, bus, t) {
      return [makePad(a, bus, [NOTE(28), NOTE(35), NOTE(40)], 'sawtooth', 420, 0.06), makeWind(a, bus)];
    },
    step(a, bus, i, t, st, beat) {
      const bar = Math.floor(i / 8), pos = i % 8;
      if (pos === 0 && bar % 2 === 0) a.drum(t, { gain: 0.25, freq: 52, dest: bus });
      if (pos === 0 && bar % 4 === 1) a.bell(NOTE(76), t, { gain: 0.05, decay: 4, dest: bus });
      if (pos === 0 && bar % 2 === 1 && Math.random() < 0.8) {
        const n = this.scale[Math.floor(Math.random() * this.scale.length)];
        bowed(a, bus, NOTE(n), t, beat * (Math.random() < 0.5 ? 4 : 6));
      }
      if (pos % 4 === 2 && Math.random() < 0.35) a.pluck(NOTE(this.scale[Math.floor(Math.random() * 4)] - 12), t, { gain: 0.07, decay: 2.2, dest: bus, bright: 1500 });
    },
  },
  // World: A hijaz-flavoured caravan theme — oud-like plucks over a camel-gait frame drum.
  world: {
    bpm: 84, scale: [57, 58, 61, 62, 64, 65, 67, 69], root: 33,
    setup(a, bus, t) {
      return [makePad(a, bus, [NOTE(33), NOTE(40), NOTE(45)], 'triangle', 600, 0.045), makeWind(a, bus)];
    },
    step(a, bus, i, t, st, beat) {
      const bar = Math.floor(i / 8), pos = i % 8;
      // 3+3+2 camel gait
      if (pos === 0) a.drum(t, { gain: 0.3, freq: 60, dest: bus });
      if (pos === 3) a.drum(t, { gain: 0.16, freq: 85, dest: bus });
      if (pos === 6) a.drum(t, { gain: 0.2, freq: 72, dest: bus });
      const rest = bar % 8 >= 6;
      if (!rest && Math.random() < (pos % 2 === 0 ? 0.6 : 0.22)) {
        st.idx = clamp(st.idx + [-2, -1, -1, 1, 1, 2, 0][Math.floor(Math.random() * 7)], 0, 11);
        const n = this.scale[st.idx % 8] + 12 * Math.floor(st.idx / 8);
        a.pluck(NOTE(n), t, { gain: 0.1 + Math.random() * 0.04, decay: 1.2, dest: bus, bright: 2400 });
        if (Math.random() < 0.2) a.pluck(NOTE(n), t + beat * 0.25, { gain: 0.05, decay: 0.8, dest: bus, bright: 2400 });
      }
      if (pos === 0 && bar % 8 === 6 && Math.random() < 0.8) bowed(a, bus, NOTE(this.scale[Math.floor(Math.random() * 5)] + 12), t, beat * 6);
    },
  },
};

function makePad(a, bus, freqs, type, cutoff, gain) {
  const ctx = a.ctx;
  const f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = cutoff; f.Q.value = 0.7;
  const lfo = ctx.createOscillator(); lfo.frequency.value = 0.07;
  const lfoG = ctx.createGain(); lfoG.gain.value = cutoff * 0.35;
  lfo.connect(lfoG).connect(f.frequency);
  const g = ctx.createGain(); g.gain.value = gain;
  const oscs = [lfo];
  for (const fr of freqs) for (const det of [-7, 7]) {
    const o = ctx.createOscillator(); o.type = type; o.frequency.value = fr; o.detune.value = det;
    o.connect(f); oscs.push(o);
  }
  f.connect(g).connect(bus);
  const r = ctx.createGain(); r.gain.value = 0.3; g.connect(r).connect(a.reverbSend);
  oscs.forEach((o) => o.start());
  return { stop: (t) => oscs.forEach((o) => { try { o.stop(t); } catch { /* already stopped */ } }) };
}

function makeWind(a, bus) {
  const ctx = a.ctx;
  const s = ctx.createBufferSource(); s.buffer = a.noiseBuf; s.loop = true;
  const f = ctx.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = 500; f.Q.value = 0.6;
  const lfo = ctx.createOscillator(); lfo.frequency.value = 0.05; const lg = ctx.createGain(); lg.gain.value = 250; lfo.connect(lg).connect(f.frequency);
  const g = ctx.createGain(); g.gain.value = 0.035;
  s.connect(f).connect(g).connect(bus); s.start(); lfo.start();
  return { stop: (t) => { s.stop(t); lfo.stop(t); } };
}

function bowed(a, bus, freq, t, dur) {
  const ctx = a.ctx;
  const o = ctx.createOscillator(); o.type = 'sawtooth'; o.frequency.value = freq;
  const vib = ctx.createOscillator(); vib.frequency.value = 5.2; const vg = ctx.createGain(); vg.gain.setValueAtTime(0, t); vg.gain.linearRampToValueAtTime(freq * 0.012, t + dur * 0.5);
  vib.connect(vg).connect(o.frequency);
  o.frequency.setValueAtTime(freq * 0.97, t); o.frequency.exponentialRampToValueAtTime(freq, t + 0.25); // slide into note
  const f = ctx.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = freq * 2.2; f.Q.value = 1.2;
  const g = ctx.createGain();
  g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.09, t + dur * 0.35); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  o.connect(f).connect(g).connect(bus);
  const r = ctx.createGain(); r.gain.value = 0.5; g.connect(r).connect(a.reverbSend);
  o.start(t); vib.start(t); o.stop(t + dur + 0.1); vib.stop(t + dur + 0.1);
}

class MusicTrack {
  constructor(audio, name, fade) {
    this.audio = audio; this.name = name;
    const ctx = audio.ctx;
    this.bus = ctx.createGain(); this.bus.gain.value = 0.0001;
    this.bus.connect(audio.musicBus);
    this.bus.gain.setValueAtTime(0.0001, ctx.currentTime);
    this.bus.gain.exponentialRampToValueAtTime(1, ctx.currentTime + fade);
    const buf = audio.buffers.get(`music:${name}`);
    if (buf) { // external file overrides procedural music
      const s = ctx.createBufferSource(); s.buffer = buf; s.loop = true; s.connect(this.bus); s.start();
      this.voices = [{ stop: (t) => s.stop(t) }];
      return;
    }
    const def = TRACKS[name];
    if (!def) { this.voices = []; return; }
    this.def = def; this.state = { idx: 4 };
    this.voices = def.setup(audio, this.bus, ctx.currentTime) || [];
    this.stepDur = 60 / def.bpm / 2; // eighth notes
    this.nextTime = ctx.currentTime + 0.1; this.i = 0;
    this.timer = setInterval(() => this._schedule(), 90);
  }

  _schedule() {
    const ctx = this.audio.ctx;
    while (this.nextTime < ctx.currentTime + 0.35) {
      this.def.step(this.audio, this.bus, this.i, this.nextTime, this.state, this.stepDur * 2);
      this.nextTime += this.stepDur; this.i++;
    }
  }

  stop(fade = 1.5) {
    const ctx = this.audio.ctx, t = ctx.currentTime;
    clearInterval(this.timer);
    this.bus.gain.cancelScheduledValues(t);
    this.bus.gain.setValueAtTime(Math.max(0.0001, this.bus.gain.value), t);
    this.bus.gain.exponentialRampToValueAtTime(0.0001, t + fade);
    this.voices.forEach((v) => v.stop(t + fade + 0.1));
    setTimeout(() => this.bus.disconnect(), (fade + 0.5) * 1000);
  }
}
