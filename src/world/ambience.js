// Ambient soundscape driven by the world state: wind (follows the weather), rain,
// running water near rivers and lakes, city murmur and bells, birdsong by day,
// crickets and owls at night, thunder after lightning. All procedural Web Audio.
import { dominantStyle } from './terrain.js';
import { cityAt } from '../logic/zones.js';

export class Ambience {
  constructor(audio) { this.audio = audio; this.beds = null; this.t = 0; this.chirpT = 2; this.bellT = 8; }

  _init() {
    const a = this.audio, ctx = a.ctx;
    if (!ctx || ctx.state !== 'running') return false;
    const buf = a._noiseBuffer(4);
    const bed = (type, freq, q) => {
      const src = ctx.createBufferSource(); src.buffer = buf; src.loop = true;
      const f = ctx.createBiquadFilter(); f.type = type; f.frequency.value = freq; f.Q.value = q;
      const g = ctx.createGain(); g.gain.value = 0;
      src.connect(f).connect(g).connect(a.sfxBus); src.start();
      return { src, f, g };
    };
    this.beds = { wind: bed('lowpass', 500, 0.6), rain: bed('highpass', 2500, 0.4), river: bed('bandpass', 900, 0.5), city: bed('bandpass', 380, 0.8), surf: bed('lowpass', 420, 0.7), falls: bed('bandpass', 1400, 0.4) };
    return true;
  }

  /** @param s { pos, sky, hf, inDoorsCity } */
  update(dt, pos, sky, hf) {
    if (!this.beds && !this._init()) return;
    const a = this.audio, ctx = a.ctx, now = ctx.currentTime;
    this.t += dt;
    const W = sky.wk, set = (b, v, f) => { b.g.gain.setTargetAtTime(v, now, 0.6); if (f) b.f.frequency.setTargetAtTime(f, now, 0.8); };
    const city = cityAt(pos.x, pos.z);
    // water: probe a few points around the player
    let water = 0;
    for (let i = 0; i < 8; i++) {
      const ang = i / 8 * Math.PI * 2, x = pos.x + Math.cos(ang) * 14, z = pos.z + Math.sin(ang) * 14;
      if (hf.waterAt(x, z) > hf.ground(x, z) + 0.2) water++;
    }
    if (hf.waterAt(pos.x, pos.z) > hf.ground(pos.x, pos.z)) water += 3;
    set(this.beds.wind, 0.015 + W.wind * 0.02 + W.sand * 0.05, 300 + W.wind * 200);
    set(this.beds.rain, W.rain * 0.07);
    set(this.beds.river, Math.min(1, water / 6) * 0.05);
    set(this.beds.city, city ? 0.022 * (1 - sky.night * 0.6) : 0);
    // the sea: surf that swells and breaks; waterfalls: a steady roar
    let sea = 0;
    if (pos.z > 900) for (let i = 0; i < 8; i++) { const ang = i / 8 * Math.PI * 2, x = pos.x + Math.cos(ang) * 45, z = pos.z + Math.sin(ang) * 45; if (z > 1000 && hf.waterAt(x, z) === 0 && hf.ground(x, z) < -0.5) sea++; }
    const swell = 0.55 + 0.45 * Math.sin(this.t * 0.9) * Math.sin(this.t * 0.37 + 1);
    set(this.beds.surf, Math.min(1, sea / 4) * 0.07 * swell * (1 + W.wind * 0.6), 300 + swell * 500);
    const fd = this.fallsNear ? this.fallsNear(pos) : Infinity;
    set(this.beds.falls, fd < 90 ? 0.08 * (1 - fd / 90) : 0);
    const st = dominantStyle(pos.x, pos.z), green = ['meadow', 'forest', 'swamp', 'steppe', 'darkforest', 'farmland', 'jungle', 'coast', 'island'].includes(st);
    // birdsong (day) / crickets and owls (night)
    this.chirpT -= dt;
    if (this.chirpT <= 0 && W.rain < 0.4) {
      const t = now + 0.05;
      if (sky.night < 0.4 && green && !city) {
        this.chirpT = 1.5 + Math.random() * 4;
        const f = 2400 + Math.random() * 1800, n = 2 + Math.floor(Math.random() * 4);
        for (let i = 0; i < n; i++) a.osc('sine', f, t + i * 0.11, 0.08, { gain: 0.018, glideTo: f * (1.2 + Math.random() * 0.3), reverb: 0.25 });
      } else if (sky.night > 0.6 && !['snow', 'volcanic'].includes(st)) {
        this.chirpT = 0.6 + Math.random() * 1.2;
        for (let i = 0; i < 3; i++) a.osc('sine', 4300 + Math.random() * 200, t + i * 0.05, 0.03, { gain: 0.008, reverb: 0.1 });
        if (Math.random() < 0.05 && green) { a.osc('sine', 420, t + 0.3, 0.35, { gain: 0.03, glideTo: 380, reverb: 0.5 }); a.osc('sine', 400, t + 0.8, 0.5, { gain: 0.03, glideTo: 360, reverb: 0.5 }); }
      } else this.chirpT = 2;
    }
    // temple bells in town
    this.bellT -= dt;
    if (this.bellT <= 0) { this.bellT = 14 + Math.random() * 20; if (city) a.bell(city === 'aurelion' ? 523 : 392, now + 0.1, { gain: 0.025, decay: 4, reverb: 0.9 }); }
  }

  thunder() { this.audio.play('thunder'); }

  stop() {
    if (!this.beds) return;
    const now = this.audio.ctx.currentTime;
    for (const b of Object.values(this.beds)) b.g.gain.setTargetAtTime(0, now, 0.3);
  }
}
