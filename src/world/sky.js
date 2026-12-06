// Day/night cycle and regional weather. Time of day and weather are derived from
// the wall clock (so every client in a region sees the same sky — the Phase 5
// server will broadcast the same values). Weather depends on the climate of the
// region the player stands in: rain and storms in temperate lands, sandstorms in
// the desert, snow and blizzards in the peaks, fog in the swamp, ash in the basin.
import * as THREE from 'three';
import { dominantStyle } from './terrain.js';
import { WIND } from './vegetation.js';

export const DAY_SECONDS = 40 * 60;      // one full day = 40 real minutes
export const WEATHER_SLOT = 6 * 60;      // weather may change every 6 minutes
const CLIMATE = { desert: 'arid', canyon: 'arid', ravine: 'arid', citadel: 'arid', ruins: 'arid', snow: 'snow', swamp: 'swamp', volcanic: 'ash', coast: 'coastal', island: 'tropical', jungle: 'tropical' };
const TABLE = {
  temperate: [['clear', 0.38], ['cloudy', 0.2], ['rain', 0.16], ['storm', 0.08], ['fog', 0.18]],
  arid: [['clear', 0.55], ['windy', 0.25], ['sandstorm', 0.2]],
  snow: [['clear', 0.3], ['snow', 0.45], ['blizzard', 0.25]],
  swamp: [['fog', 0.5], ['rain', 0.3], ['cloudy', 0.2]],
  ash: [['ash', 1]],
  coastal: [['clear', 0.4], ['cloudy', 0.2], ['windy', 0.15], ['fog', 0.15], ['rain', 0.1]],
  tropical: [['clear', 0.45], ['rain', 0.25], ['storm', 0.15], ['fog', 0.15]],
};
export const WEATHER_NAMES = { clear: 'Clear', cloudy: 'Overcast', rain: 'Rain', storm: 'Thunderstorm', fog: 'Fog', windy: 'Windy', sandstorm: 'Sandstorm', snow: 'Snowfall', blizzard: 'Blizzard', ash: 'Ashfall' };

const hash = (n) => { n = (n ^ 61) ^ (n >>> 16); n = n + (n << 3); n ^= n >>> 4; n = Math.imul(n, 0x27d4eb2d); n ^= n >>> 15; return (n >>> 0) / 4294967296; };

export function weatherFor(climate, slot) {
  const r = hash(slot * 31 + climate.length * 7919 + climate.charCodeAt(0));
  let acc = 0;
  for (const [k, w] of TABLE[climate]) { acc += w; if (r < acc) return k; }
  return TABLE[climate][0][0];
}

// sky keyframes by sun elevation
const KEYS = [
  { e: -1.0, top: '#060a18', hor: '#141c34', bot: '#0a0c14', fog: '#161c2c', sun: '#9fb4ff', si: 0.35, hs: '#5a6a9a', hg: '#1a1a22', hi: 0.35, env: 0.12, stars: 1 },
  { e: -0.12, top: '#0e1430', hor: '#3a3450', bot: '#18141a', fog: '#2c2c40', sun: '#a0b0ff', si: 0.3, hs: '#6a6a9a', hg: '#2a2228', hi: 0.45, env: 0.18, stars: 0.6 },
  { e: 0.02, top: '#2e3a6a', hor: '#e8875a', bot: '#5a3a2a', fog: '#c08a6a', sun: '#ffb070', si: 1.6, hs: '#a8a0c0', hg: '#6a4a38', hi: 0.7, env: 0.3, stars: 0.1 },
  { e: 0.25, top: '#3b6aa8', hor: '#e8d2b0', bot: '#b89470', fog: '#dcc8aa', sun: '#ffe2b0', si: 2.6, hs: '#bcd4ff', hg: '#8a6a48', hi: 1.0, env: 0.45, stars: 0 },
  { e: 1.0, top: '#3c70b8', hor: '#dcd8cc', bot: '#b89470', fog: '#d4d2c8', sun: '#fff1d6', si: 3.0, hs: '#bcd4ff', hg: '#8a6a48', hi: 1.1, env: 0.5, stars: 0 },
];
const C = (h) => new THREE.Color(h);
const KC = KEYS.map((k) => ({ ...k, top: C(k.top), hor: C(k.hor), bot: C(k.bot), fog: C(k.fog), sun: C(k.sun), hs: C(k.hs), hg: C(k.hg) }));

export function createSky({ scene, sun, hemi, dome, fogColor, terrainMat, ambient, ibl = false }) {
  // with the HDRI the sky itself lights the scene, so the flat hemisphere fill is reduced
  const hemiK = ibl ? 0.45 : 1, envK = ibl ? 1.7 : 1;
  const U = dome.material.uniforms;
  const state = {
    lightDir: new THREE.Vector3(0, 1, 0), sunDir: new THREE.Vector3(), tod: 0.4, night: 0, elevation: 1,
    climate: 'temperate', weather: 'clear', wk: { rain: 0, snow: 0, sand: 0, ash: 0, fog: 0, cloud: 0, wind: 0 },
    flash: 0, nextFlash: 8, onThunder: null, timeOffset: 0, forced: null,
  };
  // ---- precipitation (rain streaks + one point system for snow / sand / ash)
  const RN = 1600, rainGeo = new THREE.BufferGeometry(), rainPos = new Float32Array(RN * 6);
  rainGeo.setAttribute('position', new THREE.BufferAttribute(rainPos, 3));
  const rain = new THREE.LineSegments(rainGeo, new THREE.LineBasicMaterial({ color: '#b8c8d8', transparent: true, opacity: 0.45, depthWrite: false }));
  rain.frustumCulled = false; rain.visible = false; scene.add(rain);
  const PN = 2200, partGeo = new THREE.BufferGeometry(), partPos = new Float32Array(PN * 3);
  partGeo.setAttribute('position', new THREE.BufferAttribute(partPos, 3));
  const partMat = new THREE.PointsMaterial({ color: '#ffffff', size: 0.12, transparent: true, opacity: 0.85, depthWrite: false });
  const parts = new THREE.Points(partGeo, partMat); parts.frustumCulled = false; parts.visible = false; scene.add(parts);
  const seed = (arr, n, stride, box) => { for (let i = 0; i < n; i++) for (let k = 0; k < stride; k += 3) { arr[i * stride + k] = (Math.random() - 0.5) * box; arr[i * stride + k + 1] = Math.random() * 30; arr[i * stride + k + 2] = (Math.random() - 0.5) * box; } };
  seed(rainPos, RN, 6, 70); seed(partPos, PN, 3, 70);
  for (let i = 0; i < RN; i++) { rainPos[i * 6 + 3] = rainPos[i * 6]; rainPos[i * 6 + 4] = rainPos[i * 6 + 1] + 0.7; rainPos[i * 6 + 5] = rainPos[i * 6 + 2]; }
  // ---- moon
  const moon = new THREE.Mesh(new THREE.CircleGeometry(34, 32), new THREE.MeshBasicMaterial({ color: '#f2f0e6', fog: false, transparent: true }));
  moon.renderOrder = -9; scene.add(moon);
  const baseRough = terrainMat.roughness, baseColor = terrainMat.color.clone();
  const tmp = { top: new THREE.Color(), hor: new THREE.Color(), bot: new THREE.Color(), fog: new THREE.Color(), sun: new THREE.Color(), hs: new THREE.Color(), hg: new THREE.Color() };
  const grey = new THREE.Color('#8a8e96'), sandC = new THREE.Color('#c8925a'), snowC = new THREE.Color('#dfe6ee'), ashC = new THREE.Color('#5a4a44'), fogC = new THREE.Color('#c8ccd0');

  function sample(e) {
    let i = 0; while (i < KC.length - 2 && e > KC[i + 1].e) i++;
    const a = KC[i], b = KC[i + 1], t = Math.min(1, Math.max(0, (e - a.e) / (b.e - a.e)));
    for (const k of ['top', 'hor', 'bot', 'fog', 'sun', 'hs', 'hg']) tmp[k].copy(a[k]).lerp(b[k], t);
    return { si: a.si + (b.si - a.si) * t, hi: a.hi + (b.hi - a.hi) * t, env: a.env + (b.env - a.env) * t, stars: a.stars + (b.stars - a.stars) * t };
  }

  state.update = (dt, p, t) => {
    const now = Date.now() / 1000;
    state.tod = ((now + state.timeOffset) / DAY_SECONDS + 0.3) % 1;
    const a = (state.tod - 0.25) * Math.PI * 2, elev = Math.sin(a);
    state.elevation = elev;
    state.sunDir.set(-Math.cos(a) * 0.85, elev, 0.42).normalize();
    const sunUp = elev > -0.05;
    state.lightDir.copy(sunUp ? state.sunDir : state.sunDir.clone().negate()).setY(Math.max(0.25, Math.abs(state.lightDir.y))).normalize();
    if (sunUp) state.lightDir.copy(state.sunDir).setY(Math.max(0.12, state.sunDir.y)).normalize();
    else { state.lightDir.copy(state.sunDir).negate(); state.lightDir.y = Math.max(0.3, state.lightDir.y); state.lightDir.normalize(); }
    state.night = Math.min(1, Math.max(0, (-elev + 0.05) / 0.25));
    scene.userData.night = state.night;
    // weather target for the local climate
    state.climate = CLIMATE[dominantStyle(p.x, p.z)] || 'temperate';
    state.weather = state.forced || weatherFor(state.climate, Math.floor(now / WEATHER_SLOT));
    const want = { rain: 0, snow: 0, sand: 0, ash: 0, fog: 0, cloud: 0, wind: 0.6 };
    switch (state.weather) {
      case 'cloudy': want.cloud = 0.7; want.wind = 1; break;
      case 'rain': want.rain = 0.6; want.cloud = 0.8; want.fog = 0.25; want.wind = 1.3; break;
      case 'storm': want.rain = 1; want.cloud = 1; want.fog = 0.35; want.wind = 2.4; break;
      case 'fog': want.fog = 1; want.cloud = 0.4; want.wind = 0.3; break;
      case 'windy': want.wind = 2.6; want.sand = 0.25; break;
      case 'sandstorm': want.sand = 1; want.fog = 0.9; want.cloud = 0.5; want.wind = 3.5; break;
      case 'snow': want.snow = 0.6; want.cloud = 0.6; want.fog = 0.3; want.wind = 1; break;
      case 'blizzard': want.snow = 1; want.cloud = 0.9; want.fog = 1; want.wind = 3.5; break;
      case 'ash': want.ash = 0.8; want.cloud = 0.6; want.fog = 0.45; want.wind = 0.8; break;
    }
    const k = 1 - Math.exp(-dt / 4);
    for (const key in want) state.wk[key] += (want[key] - state.wk[key]) * k;
    const W = state.wk;
    // ---- colours
    const s = sample(elev);
    const overcast = Math.max(W.cloud, W.fog * 0.6);
    tmp.top.lerp(grey, overcast * 0.6 * (1 - state.night * 0.7)); tmp.hor.lerp(grey, overcast * 0.5 * (1 - state.night * 0.7));
    tmp.fog.lerp(W.sand > 0.2 ? sandC : W.snow > 0.2 ? snowC : W.ash > 0.2 ? ashC : fogC, Math.min(1, W.fog * 0.8 + W.sand * 0.4) * (1 - state.night * 0.6));
    if (W.sand > 0.05) tmp.hor.lerp(sandC, W.sand * 0.8);
    U.uTop.value.copy(tmp.top); U.uHorizon.value.copy(tmp.hor); U.uBottom.value.copy(tmp.bot);
    U.uSunDir.value.copy(state.sunDir); U.uSun.value.copy(tmp.sun).multiplyScalar((1 - overcast * 0.8) * (sunUp ? 1 : 0));
    U.uStars.value = s.stars * (1 - overcast);
    fogColor.copy(tmp.fog); scene.background = fogColor;
    scene.fog.color.copy(tmp.fog);
    scene.fog.density = 0.0026 * (1 + W.fog * 5 + W.sand * 5 + W.snow * 1.5 + W.rain * 0.8 + state.night * 0.3);
    sun.color.copy(tmp.sun);
    sun.intensity = s.si * (1 - overcast * 0.65);
    // lightning
    if (state.weather === 'storm') {
      state.nextFlash -= dt;
      if (state.nextFlash <= 0) { state.flash = 1; state.nextFlash = 6 + Math.random() * 12; setTimeout(() => state.onThunder?.(), 400 + Math.random() * 1600); }
    }
    state.flash = Math.max(0, state.flash - dt * 3.5);
    hemi.color.copy(tmp.hs); hemi.groundColor.copy(tmp.hg);
    hemi.intensity = s.hi * hemiK * (1 - overcast * 0.3) + state.flash * 3;
    scene.environmentIntensity = s.env * envK * (1 - overcast * 0.3);
    // wet ground while raining
    const wet = Math.min(1, W.rain * 1.4);
    terrainMat.roughness = baseRough - wet * 0.4;
    terrainMat.color.copy(baseColor).multiplyScalar(1 - wet * 0.22);
    WIND.value = W.wind;
    ambient.visible = W.rain < 0.3 && W.snow < 0.3 && W.sand < 0.3;
    // moon
    const md = state.sunDir.clone().negate();
    moon.position.set(p.x + md.x * 1300, Math.max(60, md.y * 1300), p.z + md.z * 1300); moon.lookAt(p.x, 0, p.z);
    moon.material.opacity = state.night * (1 - overcast * 0.9);
    moon.visible = moon.material.opacity > 0.02;
    // ---- precipitation around the player
    rain.visible = W.rain > 0.03;
    if (rain.visible) {
      const n = Math.floor(RN * W.rain), fall = 26 * dt, slant = W.wind * 0.12;
      for (let i = 0; i < RN; i++) {
        const o = i * 6;
        if (i >= n) { rainPos[o + 1] = -1000; rainPos[o + 4] = -1000; continue; }
        rainPos[o + 1] -= fall; rainPos[o] += slant * fall * 0.3;
        if (rainPos[o + 1] < -2 || rainPos[o + 1] > 100) { rainPos[o] = (Math.random() - 0.5) * 70; rainPos[o + 2] = (Math.random() - 0.5) * 70; rainPos[o + 1] = 20 + Math.random() * 10; }
        rainPos[o + 3] = rainPos[o] - slant * 0.5; rainPos[o + 4] = rainPos[o + 1] + 0.8; rainPos[o + 5] = rainPos[o + 2];
      }
      rainGeo.attributes.position.needsUpdate = true;
      rain.position.set(p.x, p.y - 2, p.z);
      rain.material.opacity = 0.25 + W.rain * 0.3;
    }
    const pk = W.snow > W.sand && W.snow > W.ash ? 'snow' : W.sand > W.ash ? 'sand' : 'ash';
    const pAmt = Math.max(W.snow, W.sand, W.ash);
    parts.visible = pAmt > 0.03;
    if (parts.visible) {
      partMat.color.set(pk === 'snow' ? '#ffffff' : pk === 'sand' ? '#d8a868' : '#6a5a54');
      partMat.size = pk === 'snow' ? 0.14 : pk === 'sand' ? 0.07 : 0.1;
      const n = Math.floor(PN * pAmt), fallV = pk === 'snow' ? 2.2 : pk === 'sand' ? 0.6 : 1.2, side = W.wind * (pk === 'sand' ? 5 : 1.6);
      for (let i = 0; i < PN; i++) {
        const o = i * 3;
        if (i >= n) { partPos[o + 1] = -1000; continue; }
        partPos[o + 1] -= fallV * dt; partPos[o] += side * dt + Math.sin(t + i) * 0.01; partPos[o + 2] += Math.cos(t * 0.7 + i) * 0.01;
        if (partPos[o + 1] < -2 || partPos[o] > 35 || partPos[o + 1] > 100) { partPos[o] = -35 + Math.random() * 70 * (side > 2 ? 0.2 : 1); partPos[o + 2] = (Math.random() - 0.5) * 70; partPos[o + 1] = Math.random() * 24; }
      }
      partGeo.attributes.position.needsUpdate = true;
      parts.position.set(p.x, p.y - 2, p.z);
    }
  };
  state.clock = () => { const m = Math.floor(state.tod * 24 * 60); return `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`; };
  state.update(0, new THREE.Vector3(), 0);
  return state;
}
