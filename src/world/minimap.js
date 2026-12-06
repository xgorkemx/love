// Minimap + world map. A base image is rendered once from the real heightfield
// (terrain colours with hill shading, baked river/lake water), roads, bridges,
// buildings and walls, so the map always matches the 3D world it describes.
// Hunting-zone overlays on the world map are generated from the live spawn table
// (MonsterManager.levelInfo), never typed by hand.
import * as THREE from 'three';
import { WORLD } from './terrain.js';
import { ZONES, CITIES, difficulty } from '../logic/zones.js';
import { MONSTERS } from '../logic/combat.js';

const PX_PER_M = 0.8;  // base image: 2840 m × 1560 m → 2272 × 1248 px

export function buildBaseMap(env) {
  const hf = env.heightfield;
  const step = 2;                                // sample every 2nd vertex (5 m)
  const SW = Math.floor(hf.nx / step) + 1, SH = Math.floor(hf.nz / step) + 1;
  const small = document.createElement('canvas'); small.width = SW; small.height = SH;
  const sctx = small.getContext('2d');
  const img = sctx.createImageData(SW, SH);
  const c = new THREE.Color(), n = new THREE.Vector3(), light = new THREE.Vector3(-0.6, 0.7, -0.4).normalize();
  const deep = new THREE.Color('#2f6f8c'), shallow = new THREE.Color('#4f9ab0');
  for (let j = 0; j < SH; j++) for (let i = 0; i < SW; i++) {
    const vi = Math.min(hf.nx, i * step), vj = Math.min(hf.nz, j * step);
    hf._vertexColor(vi, vj, c, n);
    const k = vj * hf.W + vi, y = hf.h[k], w = hf.water[k];
    let shade = 0.7 + 0.5 * Math.max(0, n.dot(light));
    if (w > y + 0.05) { c.copy(shallow).lerp(deep, Math.min(1, (w - y) / 3)); shade = 1; }
    const o = (j * SW + i) * 4;
    img.data[o] = Math.min(255, linToSrgb(c.r) * shade * 255); img.data[o + 1] = Math.min(255, linToSrgb(c.g) * shade * 255);
    img.data[o + 2] = Math.min(255, linToSrgb(c.b) * shade * 255); img.data[o + 3] = 255;
  }
  sctx.putImageData(img, 0, 0);

  const s = PX_PER_M;
  const cv = document.createElement('canvas'); cv.width = Math.round(WORLD.sizeX * s); cv.height = Math.round(WORLD.sizeZ * s);
  const ctx = cv.getContext('2d');
  ctx.imageSmoothingEnabled = true;
  ctx.drawImage(small, 0, 0, cv.width, cv.height);
  const X = (x) => (x - WORLD.x0) * s, Z = (z) => (z - WORLD.z0) * s;
  const f = env.mapFeatures;

  // roads
  ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  for (const pts of f.roads) {
    ctx.beginPath(); pts.forEach(([x, z], i) => (i ? ctx.lineTo(X(x), Z(z)) : ctx.moveTo(X(x), Z(z))));
    ctx.strokeStyle = 'rgba(70,52,30,0.55)'; ctx.lineWidth = 5 * s + 2; ctx.stroke();
    ctx.strokeStyle = 'rgba(222,198,148,0.92)'; ctx.lineWidth = 5 * s; ctx.stroke();
  }
  ctx.fillStyle = '#b9a98c';
  for (const r of f.paved || []) ctx.fillRect(X(r.x0), Z(r.z0), (r.x1 - r.x0) * s, (r.z1 - r.z0) * s);
  // bridges
  for (const b of f.bridges || []) {
    ctx.save(); ctx.translate(X(b.x), Z(b.z)); ctx.rotate(-b.yaw);
    ctx.fillStyle = b.kind === 'stone' ? '#c8bca8' : '#8a6038'; ctx.strokeStyle = '#2a1a0a'; ctx.lineWidth = 1;
    ctx.fillRect(-b.width / 2 * s - 1, -b.len / 2 * s, b.width * s + 2, b.len * s); ctx.strokeRect(-b.width / 2 * s - 1, -b.len / 2 * s, b.width * s + 2, b.len * s);
    ctx.restore();
  }
  // buildings, walls, towers
  for (const b of f.boxes) {
    if (b.kind === 'rail') continue;
    ctx.save(); ctx.translate(X(b.x), Z(b.z)); ctx.rotate(-b.yaw);
    ctx.fillStyle = b.kind === 'wall' ? '#6b5640' : b.kind === 'temple' ? '#7a3328' : b.kind === 'ruin' ? '#7b6e5c' : '#a7855c';
    ctx.fillRect(-b.hx * s, -b.hz * s, Math.max(1, b.hx * 2 * s), Math.max(1, b.hz * 2 * s));
    ctx.restore();
  }
  for (const ci of f.circles) {
    if (ci.kind === 'npc') continue;
    ctx.beginPath(); ctx.arc(X(ci.x), Z(ci.z), Math.max(0.8, ci.r * s), 0, Math.PI * 2);
    ctx.fillStyle = ci.kind === 'rock' ? '#6d655d' : '#5a4632'; ctx.fill();
  }
  // world edge
  ctx.strokeStyle = 'rgba(10,6,2,0.9)'; ctx.lineWidth = 6; ctx.strokeRect(0, 0, cv.width, cv.height);
  return { canvas: cv, scale: s, X, Z };
}

function linToSrgb(v) { return v <= 0.0031308 ? v * 12.92 : 1.055 * Math.pow(v, 1 / 2.4) - 0.055; }

function drawArrow(ctx, x, y, yaw, size, fill = '#ffe7a3') {
  ctx.save(); ctx.translate(x, y); ctx.rotate(Math.PI - yaw); // yaw 0 faces +z (down on the map)
  ctx.beginPath(); ctx.moveTo(0, -size); ctx.lineTo(size * 0.65, size * 0.8); ctx.lineTo(0, size * 0.4); ctx.lineTo(-size * 0.65, size * 0.8); ctx.closePath();
  ctx.fillStyle = fill; ctx.strokeStyle = '#2a1a08'; ctx.lineWidth = 1.5; ctx.fill(); ctx.stroke();
  ctx.restore();
}

function textOutline(ctx, text, x, y, fill, dpr) {
  ctx.lineWidth = 3 * dpr; ctx.strokeStyle = 'rgba(20,12,4,0.88)'; ctx.strokeText(text, x, y);
  ctx.fillStyle = fill; ctx.fillText(text, x, y);
}

export class Minimap {
  constructor(canvas, base) {
    this.canvas = canvas; this.ctx = canvas.getContext('2d'); this.base = base;
    this.zoom = 1;   // 1 = 120 m across
    this.markers = []; // {x,z,color}
  }
  setZoom(z) { this.zoom = Math.min(3, Math.max(0.35, z)); }

  draw(px, pz, yaw, camYaw, dpr = 1) {
    const cv = this.canvas, size = cv.clientWidth * dpr;
    if (cv.width !== size) { cv.width = cv.height = size; }
    const ctx = this.ctx, b = this.base;
    const metres = 120 / this.zoom;
    const srcSize = metres * b.scale;
    ctx.clearRect(0, 0, size, size);
    ctx.save();
    ctx.beginPath(); ctx.arc(size / 2, size / 2, size / 2, 0, Math.PI * 2); ctx.clip();
    ctx.fillStyle = '#1a120a'; ctx.fillRect(0, 0, size, size);
    ctx.drawImage(b.canvas, b.X(px) - srcSize / 2, b.Z(pz) - srcSize / 2, srcSize, srcSize, 0, 0, size, size);
    const k = size / metres;
    for (const m of this.markers) {
      const mx = size / 2 + (m.x - px) * k, my = size / 2 + (m.z - pz) * k;
      ctx.beginPath(); ctx.arc(mx, my, (m.big ? 5 : 3.5) * dpr, 0, Math.PI * 2); ctx.fillStyle = m.color; ctx.fill();
      if (m.big) { ctx.strokeStyle = '#2a1a08'; ctx.lineWidth = 1.5; ctx.stroke(); }
    }
    // camera view cone
    ctx.save(); ctx.translate(size / 2, size / 2); ctx.rotate(Math.PI - camYaw);
    const cone = ctx.createRadialGradient(0, 0, 0, 0, 0, size * 0.42);
    cone.addColorStop(0, 'rgba(255,240,200,0.28)'); cone.addColorStop(1, 'rgba(255,240,200,0)');
    ctx.beginPath(); ctx.moveTo(0, 0); ctx.arc(0, 0, size * 0.42, -Math.PI / 2 - 0.5, -Math.PI / 2 + 0.5); ctx.closePath();
    ctx.fillStyle = cone; ctx.fill(); ctx.restore();
    drawArrow(ctx, size / 2, size / 2, yaw, 8 * dpr);
    ctx.restore();
    ctx.fillStyle = '#e8c36a'; ctx.font = `${11 * dpr}px Cinzel, serif`; ctx.textAlign = 'center';
    ctx.fillText('N', size / 2, 12 * dpr);
  }
}

/**
 * Zoomable, draggable world map with hunting-zone overlays. Zone level ranges,
 * monster lists and elites come from `levelInfo` (built from the spawn slots).
 */
export class WorldMap {
  constructor(canvas, base, features, { levelInfo = {}, onZone = null } = {}) {
    this.canvas = canvas; this.ctx = canvas.getContext('2d'); this.base = base; this.f = features;
    this.levelInfo = levelInfo; this.onZone = onZone;
    this.char = null; this.selected = null; this.player = { x: 0, z: 0 };
    this.view = null;            // {cx, cz, mpp} metres-per-pixel (css px)
    let drag = null;
    canvas.addEventListener('pointerdown', (e) => { drag = { x: e.clientX, y: e.clientY, moved: 0 }; canvas.setPointerCapture(e.pointerId); });
    canvas.addEventListener('pointermove', (e) => {
      if (!drag || !this.view) return;
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.moved += Math.abs(dx) + Math.abs(dy);
      this.view.cx -= dx * this.view.mpp; this.view.cz -= dy * this.view.mpp; drag.x = e.clientX; drag.y = e.clientY; this._clampView();
    });
    canvas.addEventListener('pointerup', (e) => {
      if (drag && drag.moved < 5) this._click(e);
      drag = null;
    });
    canvas.addEventListener('wheel', (e) => {
      e.preventDefault(); if (!this.view) return;
      const r = canvas.getBoundingClientRect(), u = e.clientX - r.left, v = e.clientY - r.top;
      const before = this.toWorld(u, v);
      this.view.mpp = Math.min(this._fitMpp(), Math.max(0.25, this.view.mpp * (e.deltaY > 0 ? 1.2 : 1 / 1.2)));
      const after = this.toWorld(u, v);
      this.view.cx += before.x - after.x; this.view.cz += before.z - after.z; this._clampView();
    }, { passive: false });
  }
  _fitMpp() { const w = this.canvas.clientWidth || 800, h = this.canvas.clientHeight || 440; return Math.max(WORLD.sizeX / w, WORLD.sizeZ / h); }
  _clampView() {
    const v = this.view, w = this.canvas.clientWidth * v.mpp / 2, h = this.canvas.clientHeight * v.mpp / 2;
    v.cx = Math.min(WORLD.x1 - Math.min(w, WORLD.sizeX / 2), Math.max(WORLD.x0 + Math.min(w, WORLD.sizeX / 2), v.cx));
    v.cz = Math.min(WORLD.z1 - Math.min(h, WORLD.sizeZ / 2), Math.max(WORLD.z0 + Math.min(h, WORLD.sizeZ / 2), v.cz));
  }
  resetView() { this.view = { cx: (WORLD.x0 + WORLD.x1) / 2, cz: (WORLD.z0 + WORLD.z1) / 2, mpp: this._fitMpp() }; }
  focus(x, z, mpp = 1.2) { this.view = { cx: x, cz: z, mpp: Math.min(this._fitMpp(), mpp) }; this._clampView(); }
  toWorld(u, v) { const w = this.view; return { x: w.cx + (u - this.canvas.clientWidth / 2) * w.mpp, z: w.cz + (v - this.canvas.clientHeight / 2) * w.mpp }; }
  toScreen(x, z) { const w = this.view; return [(x - w.cx) / w.mpp + this.canvas.clientWidth / 2, (z - w.cz) / w.mpp + this.canvas.clientHeight / 2]; }

  visibleZones() { const seen = this.char?.explore?.zones || []; return ZONES.filter((z) => !z.hidden || seen.includes(z.id)); }

  _click(e) {
    const r = this.canvas.getBoundingClientRect(), p = this.toWorld(e.clientX - r.left, e.clientY - r.top);
    let best = null;
    for (const z of this.visibleZones()) { const d = Math.hypot(p.x - z.x, p.z - z.z); if (d < z.r && (!best || z.r < best.r)) best = z; }
    this.selected = best?.id || null;
    this.onZone?.(best ? this.zoneInfo(best.id) : null);
  }

  /** Everything the map panel shows about a zone, derived from the spawn table. */
  zoneInfo(id) {
    const z = ZONES.find((q) => q.id === id), li = this.levelInfo[id] || { min: 0, max: 0, species: [], elites: [] };
    const lvl = this.char?.level || 1, d = Math.hypot(this.player.x - z.x, this.player.z - z.z);
    const rec = li.min ? `${Math.min(li.max, li.min + 1)}–${li.max + 2}` : '—';
    return {
      id, name: z.name, desc: z.desc, route: z.route, min: li.min, max: li.max, recommended: rec,
      difficulty: li.min ? difficulty(li.min, li.max, lvl) : { label: 'Peaceful', cls: 'green' },
      distance: Math.round(d), minLevel: z.minLevel || 0, hidden: !!z.hidden,
      monsters: li.species.map((s) => ({ name: s.name, min: s.min, max: s.max, count: s.count, rank: s.rank, aggressive: MONSTERS[s.key].aggressive })),
      elites: li.elites,
    };
  }

  draw(px, pz, yaw, dpr = 1) {
    const cv = this.canvas, W = Math.round(cv.clientWidth * dpr), H = Math.round(cv.clientHeight * dpr);
    if (!W || !H) return;
    if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; }
    if (!this.view) this.focus(px, pz, this._fitMpp() * 0.55);
    this.player = { x: px, z: pz };
    const ctx = this.ctx, b = this.base, v = this.view;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.fillStyle = '#120c06'; ctx.fillRect(0, 0, W, H);
    // base image
    const tl = this.toWorld(0, 0), br = this.toWorld(cv.clientWidth, cv.clientHeight);
    ctx.drawImage(b.canvas, b.X(tl.x), b.Z(tl.z), (br.x - tl.x) * b.scale, (br.z - tl.z) * b.scale, 0, 0, W, H);
    ctx.scale(dpr, dpr);
    const S = (x, z) => this.toScreen(x, z), zoomed = v.mpp < 0.9;
    // hunting zones
    const lvl = this.char?.level || 1;
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    for (const z of this.visibleZones()) {
      const li = this.levelInfo[z.id]; const [x, y] = S(z.x, z.z), r = z.r / v.mpp;
      const dif = li?.min ? difficulty(li.min, li.max, lvl).cls : 'green';
      const col = { grey: '160,160,160', green: '110,210,110', yellow: '240,210,90', orange: '250,150,60', red: '240,80,70' }[dif];
      ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(${col},${this.selected === z.id ? 0.22 : 0.09})`; ctx.fill();
      ctx.setLineDash(z.hidden ? [4, 4] : [8, 5]); ctx.lineWidth = this.selected === z.id ? 2.5 : 1.4; ctx.strokeStyle = `rgba(${col},0.85)`; ctx.stroke(); ctx.setLineDash([]);
      ctx.font = `600 ${zoomed ? 14 : 12}px Cinzel, serif`;
      textOutline(ctx, z.name, x, y - 8, '#f3dfae', 1);
      if (li?.min) { ctx.font = `700 ${zoomed ? 13 : 11}px Inter, sans-serif`; textOutline(ctx, `[LV ${li.min === li.max ? li.min : `${li.min}–${li.max}`}]`, x, y + 8, `rgb(${col})`, 1); }
      if (zoomed) for (const e of li?.elites || []) {
        const u = (z.uniques || []).find((q) => q[0] === e.key); if (!u) continue;
        const [ex, ey] = S(u[1], u[2]); ctx.font = '13px sans-serif'; textOutline(ctx, '☠', ex, ey, e.title === 'Rare' ? '#7ad8ff' : '#ff9a3a', 1);
      }
    }
    // cities, settlements, portals
    for (const c of Object.values(CITIES)) { const [x, y] = S(c.x, c.z - c.half - 14); ctx.font = `700 ${zoomed ? 18 : 15}px Cinzel, serif`; textOutline(ctx, c.name, x, y, '#ffe9b0', 1); }
    ctx.font = `600 ${zoomed ? 12 : 10}px Cinzel, serif`;
    const zonesShown = this.visibleZones();
    for (const st of this.f.settlements || []) {
      const [x, y] = S(st.x, st.z); ctx.beginPath(); ctx.arc(x, y, 3, 0, Math.PI * 2); ctx.fillStyle = '#ffe7a3'; ctx.fill();
      const zc = zonesShown.find((z) => Math.hypot(z.x - st.x, z.z - st.z) < 60);
      if (zc?.name === st.name) continue;                                   // same name as its zone
      const crowded = zc && Math.abs(S(zc.x, zc.z)[1] - y) < 34;            // keep clear of the zone's own label
      textOutline(ctx, st.name, x, crowded ? S(zc.x, zc.z)[1] + 28 : y + 11, '#e8d6a8', 1);
    }
    for (const p of this.f.portals || []) { const [x, y] = S(p.x, p.z); ctx.beginPath(); ctx.arc(x, y, 5, 0, Math.PI * 2); ctx.fillStyle = '#7ae8ff'; ctx.fill(); ctx.strokeStyle = '#0a2a3a'; ctx.lineWidth = 1.5; ctx.stroke(); }
    if (v.mpp < 0.45) { ctx.font = '600 11px Cinzel, serif'; for (const l of this.f.labels) { const [x, y] = S(l.x, l.z); textOutline(ctx, l.text, x, y, '#f3dfae', 1); } }
    // NPCs when zoomed in
    if (v.mpp < 0.6) for (const n of this.f.npcs || []) { const [x, y] = S(n.x, n.z); ctx.beginPath(); ctx.arc(x, y, 3, 0, Math.PI * 2); ctx.fillStyle = '#7ff0b0'; ctx.fill(); }
    const [ax, ay] = S(px, pz); drawArrow(ctx, ax, ay, yaw, 10, '#ff6a3d');
    // legend
    ctx.textAlign = 'left'; ctx.font = '11px Inter, sans-serif';
    textOutline(ctx, 'Drag to pan · wheel to zoom · click a zone for details', 10, cv.clientHeight - 12, '#d8c8a0', 1);
  }
}
