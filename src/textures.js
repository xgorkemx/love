// Procedural canvas textures. Everything visual is generated at load time so the
// client runs without any external image assets (assets/manifest.json can override).
import * as THREE from 'three';
import { mulberry32 } from './utils.js';

let maxAniso = 4;
export function setMaxAnisotropy(n) { maxAniso = n; }

const created = new Set();
/** Dispose every texture created here (used when tearing the app down). */
export function disposeAllTextures() { created.forEach((t) => t.dispose()); created.clear(); }

function canvas(w, h = w) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  return [c, c.getContext('2d')];
}

function tex(c, { repeat = [1, 1], srgb = true } = {}) {
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(repeat[0], repeat[1]);
  t.anisotropy = maxAniso;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  created.add(t);
  return t;
}

// ---------------------------------------------------------------- noise
function makeNoise(seed = 1) {
  const rnd = mulberry32(seed);
  const N = 256, grid = new Float32Array(N * N);
  for (let i = 0; i < grid.length; i++) grid[i] = rnd();
  const s = (t) => t * t * (3 - 2 * t);
  return (x, y) => {
    const xi = Math.floor(x), yi = Math.floor(y);
    const xf = s(x - xi), yf = s(y - yi);
    const x0 = xi & 255, y0 = yi & 255, x1 = (x0 + 1) & 255, y1 = (y0 + 1) & 255;
    const a = grid[y0 * N + x0], b = grid[y0 * N + x1], c = grid[y1 * N + x0], d = grid[y1 * N + x1];
    return a + (b - a) * xf + (c - a) * yf + (a - b - c + d) * xf * yf;
  };
}
/** Tileable fBm: samples wrap with period `p` cells. */
function fbm(noise, x, y, oct = 4) {
  let v = 0, amp = 0.5, f = 1;
  for (let i = 0; i < oct; i++) { v += amp * noise(x * f, y * f); f *= 2; amp *= 0.5; }
  return v;
}
function noiseImage(ctx, w, h, fn) {
  const img = ctx.getImageData(0, 0, w, h);
  const d = img.data;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = (y * w + x) * 4;
    const [r, g, b, a = 255] = fn(x, y, d[i], d[i + 1], d[i + 2]);
    d[i] = r; d[i + 1] = g; d[i + 2] = b; d[i + 3] = a;
  }
  ctx.putImageData(img, 0, 0);
}

// ---------------------------------------------------------------- stone
/** Polished stone tiles with mortar lines. Returns { map, bump }. */
export function stoneTiles({ size = 512, tiles = 4, base = [118, 108, 96], seed = 3, repeat = [1, 1], offsetRows = false, polish = 0 } = {}) {
  const [c, g] = canvas(size);
  const [hc, hg] = canvas(size);
  const noise = makeNoise(seed);
  const rnd = mulberry32(seed + 7);
  const cell = size / tiles;
  const tint = [];
  for (let i = 0; i < tiles * tiles; i++) tint.push(0.82 + rnd() * 0.3);
  hg.fillStyle = '#fff'; hg.fillRect(0, 0, size, size);
  noiseImage(g, size, size, (x, y) => {
    const row = Math.floor(y / cell);
    const ox = offsetRows && row % 2 ? cell / 2 : 0;
    const col = Math.floor(((x + ox) % size) / cell);
    const t = tint[(row % tiles) * tiles + (col % tiles)];
    const n = fbm(noise, x / 40, y / 40, 5);
    const vein = Math.pow(Math.abs(Math.sin((x * 0.6 + y * 0.25) / 22 + n * 6)), 18) * 0.25;
    const k = t * (0.75 + n * 0.45) + vein;
    return [base[0] * k, base[1] * k, base[2] * k];
  });
  // mortar grooves
  g.strokeStyle = 'rgba(20,16,12,0.85)'; g.lineWidth = Math.max(2, size / 256);
  hg.strokeStyle = '#000'; hg.lineWidth = Math.max(3, size / 170);
  for (let r = 0; r <= tiles; r++) {
    for (const ctx of [g, hg]) { ctx.beginPath(); ctx.moveTo(0, r * cell); ctx.lineTo(size, r * cell); ctx.stroke(); }
    for (let k = 0; k <= tiles; k++) {
      const ox = offsetRows && r % 2 ? cell / 2 : 0;
      const x = (k * cell - ox + size) % size;
      for (const ctx of [g, hg]) { ctx.beginPath(); ctx.moveTo(x, r * cell); ctx.lineTo(x, (r + 1) * cell); ctx.stroke(); }
    }
  }
  if (polish) { // soft highlight sheen in tiles
    g.globalCompositeOperation = 'overlay';
    g.fillStyle = `rgba(255,240,220,${polish})`; g.fillRect(0, 0, size, size);
    g.globalCompositeOperation = 'source-over';
  }
  return { map: tex(c, { repeat }), bump: tex(hc, { repeat, srgb: false }) };
}

export function stoneBlocks({ size = 512, base = [140, 128, 112], seed = 11, repeat = [1, 1] } = {}) {
  return stoneTiles({ size, tiles: 4, base, seed, repeat, offsetRows: true });
}

// ---------------------------------------------------------------- wood / lacquer
export function lacquer({ size = 256, color = [150, 28, 22], seed = 5, repeat = [1, 1] } = {}) {
  const [c, g] = canvas(size);
  const noise = makeNoise(seed);
  noiseImage(g, size, size, (x, y) => {
    const grain = fbm(noise, x / 6, y / 60, 3);
    const k = 0.78 + grain * 0.35;
    return [color[0] * k, color[1] * k, color[2] * k];
  });
  return tex(c, { repeat });
}

export function wood({ size = 256, color = [96, 62, 36], seed = 9, repeat = [1, 1] } = {}) {
  const [c, g] = canvas(size);
  const noise = makeNoise(seed);
  noiseImage(g, size, size, (x, y) => {
    const n = fbm(noise, x / 10, y / 90, 4);
    const rings = 0.5 + 0.5 * Math.sin(n * 30);
    const k = 0.7 + rings * 0.25 + n * 0.2;
    return [color[0] * k, color[1] * k, color[2] * k];
  });
  return tex(c, { repeat });
}

/** Painted beam pattern (teal / green / gold bands, typical of temple brackets). */
export function paintedBeam({ w = 512, h = 64, repeat = [1, 1] } = {}) {
  const [c, g] = canvas(w, h);
  const grad = g.createLinearGradient(0, 0, 0, h);
  grad.addColorStop(0, '#1d4d4a'); grad.addColorStop(0.5, '#2f7464'); grad.addColorStop(1, '#173a3a');
  g.fillStyle = grad; g.fillRect(0, 0, w, h);
  g.fillStyle = '#c9a14a'; g.fillRect(0, 0, w, 4); g.fillRect(0, h - 4, w, 4);
  for (let x = 0; x < w; x += 64) {
    g.fillStyle = '#244a7a';
    g.beginPath(); g.ellipse(x + 32, h / 2, 22, h / 2 - 9, 0, 0, Math.PI * 2); g.fill();
    g.strokeStyle = '#e3c070'; g.lineWidth = 2; g.stroke();
    g.fillStyle = '#e8e2cf';
    g.beginPath(); g.ellipse(x + 32, h / 2, 9, 9, 0, 0, Math.PI * 2); g.fill();
    g.fillStyle = '#a3261c';
    g.beginPath(); g.ellipse(x + 32, h / 2, 4, 4, 0, 0, Math.PI * 2); g.fill();
  }
  return tex(c, { repeat });
}

export function roofTiles({ size = 256, color = [46, 56, 66], seed = 21, repeat = [8, 8] } = {}) {
  const [c, g] = canvas(size);
  const noise = makeNoise(seed);
  const cols = 8;
  noiseImage(g, size, size, (x, y) => {
    const u = (x / size) * cols;
    const f = u - Math.floor(u);
    const ridge = Math.sin(f * Math.PI); // round tile profile
    const rowF = (y / size) * cols;
    const lap = 1 - (rowF - Math.floor(rowF)) * 0.35; // overlapping rows darker at bottom
    const n = fbm(noise, x / 16, y / 16, 3);
    const k = (0.45 + ridge * 0.6) * lap * (0.85 + n * 0.3);
    return [color[0] * k, color[1] * k, color[2] * k];
  });
  return tex(c, { repeat });
}

// ---------------------------------------------------------------- cloth / armor
/** Fabric with woven noise and optional embroidered motif. */
export function fabric({ size = 256, color = [120, 30, 30], trim = null, motif = 'none', seed = 31, repeat = [1, 1] } = {}) {
  const [c, g] = canvas(size);
  const noise = makeNoise(seed);
  noiseImage(g, size, size, (x, y) => {
    const weave = ((x % 4 < 2) ^ (y % 4 < 2)) ? 1.04 : 0.96;
    const n = fbm(noise, x / 20, y / 20, 3);
    const k = weave * (0.82 + n * 0.3);
    return [color[0] * k, color[1] * k, color[2] * k];
  });
  if (motif === 'clouds' && trim) {
    g.strokeStyle = trim; g.lineWidth = 2; g.globalAlpha = 0.55;
    for (let i = 0; i < 6; i++) {
      const x = ((i * 97) % size), y = ((i * 61) % size);
      for (let r = 6; r <= 18; r += 6) { g.beginPath(); g.arc(x, y, r, Math.PI, Math.PI * 2.4); g.stroke(); }
    }
    g.globalAlpha = 1;
  } else if (motif === 'diamond' && trim) {
    g.strokeStyle = trim; g.lineWidth = 1.5; g.globalAlpha = 0.5;
    for (let i = -size; i < size * 2; i += 32) {
      g.beginPath(); g.moveTo(i, 0); g.lineTo(i + size, size); g.stroke();
      g.beginPath(); g.moveTo(i, size); g.lineTo(i + size, 0); g.stroke();
    }
    g.globalAlpha = 1;
  }
  if (trim) { g.fillStyle = trim; g.fillRect(0, size - 14, size, 8); g.fillRect(0, 6, size, 3); }
  return tex(c, { repeat });
}

/** Lamellar armor: rows of small laced plates. Returns { map, bump }. */
export function lamellar({ size = 256, plate = [150, 40, 30], lace = '#d9b45a', seed = 41, repeat = [1, 1] } = {}) {
  const [c, g] = canvas(size);
  const [hc, hg] = canvas(size);
  const noise = makeNoise(seed);
  const pw = size / 10, ph = size / 6;
  noiseImage(g, size, size, (x, y) => {
    const row = Math.floor(y / ph);
    const ox = row % 2 ? pw / 2 : 0;
    const fx = (((x + ox) % pw) / pw), fy = (y % ph) / ph;
    const edge = Math.min(fx, 1 - fx, fy, 1 - fy);
    const k = (edge < 0.07 ? 0.35 : 0.85 + 0.25 * (1 - fy)) * (0.85 + fbm(noise, x / 12, y / 12, 2) * 0.3);
    return [plate[0] * k, plate[1] * k, plate[2] * k];
  });
  noiseImage(hg, size, size, (x, y) => {
    const row = Math.floor(y / ph);
    const ox = row % 2 ? pw / 2 : 0;
    const fx = (((x + ox) % pw) / pw), fy = (y % ph) / ph;
    const edge = Math.min(fx, 1 - fx, fy, 1 - fy);
    const v = edge < 0.07 ? 30 : 160 + 90 * (1 - fy);
    return [v, v, v];
  });
  g.fillStyle = lace;
  for (let r = 0; r < 6; r++) for (let k = 0; k < 11; k++) {
    const x = k * pw + (r % 2 ? pw / 2 : 0) - pw / 2, y = r * ph + ph * 0.18;
    g.fillRect(x - 1.5, y, 3, ph * 0.14);
  }
  return { map: tex(c, { repeat }), bump: tex(hc, { repeat, srgb: false }) };
}

/** Brushed metal colour + roughness variation. */
export function metal({ size = 256, color = [170, 172, 178], seed = 51, repeat = [1, 1] } = {}) {
  const [c, g] = canvas(size);
  const [rc, rg] = canvas(size);
  const noise = makeNoise(seed);
  noiseImage(g, size, size, (x, y) => {
    const brush = fbm(noise, x / 2, y / 50, 3);
    const k = 0.85 + brush * 0.25;
    return [color[0] * k, color[1] * k, color[2] * k];
  });
  noiseImage(rg, size, size, (x, y) => {
    const v = 90 + fbm(noise, x / 30 + 9, y / 30, 4) * 120;
    return [v, v, v];
  });
  return { map: tex(c, { repeat }), rough: tex(rc, { repeat, srgb: false }) };
}

export function leather({ size = 256, color = [92, 58, 34], seed = 61, repeat = [1, 1] } = {}) {
  const [c, g] = canvas(size);
  const noise = makeNoise(seed);
  noiseImage(g, size, size, (x, y) => {
    const n = fbm(noise, x / 7, y / 7, 4);
    const k = 0.7 + n * 0.5;
    return [color[0] * k, color[1] * k, color[2] * k];
  });
  g.strokeStyle = 'rgba(230,200,150,0.35)'; g.setLineDash([4, 4]); g.lineWidth = 1.5;
  g.strokeRect(6, 6, size - 12, size - 12);
  return tex(c, { repeat });
}

export function skinTexture({ size = 128, tone = [222, 178, 140], seed = 71 } = {}) {
  const [c, g] = canvas(size);
  const noise = makeNoise(seed);
  noiseImage(g, size, size, (x, y) => {
    const n = fbm(noise, x / 9, y / 9, 3);
    const k = 0.94 + n * 0.1;
    return [tone[0] * k, tone[1] * k, tone[2] * k];
  });
  return tex(c);
}

export function hairTexture({ size = 128, seed = 81 } = {}) {
  // Greyscale strands; colour comes from material.color so it can be tinted live.
  const [c, g] = canvas(size);
  const noise = makeNoise(seed);
  noiseImage(g, size, size, (x, y) => {
    const strand = 0.55 + 0.45 * fbm(noise, x / 1.5, y / 40, 3);
    const v = 255 * strand;
    return [v, v, v];
  });
  return tex(c, { repeat: [2, 1] });
}

// ---------------------------------------------------------------- emblems
export function shieldEastern({ size = 512 } = {}) {
  const [c, g] = canvas(size);
  const cx = size / 2;
  const grad = g.createRadialGradient(cx * 0.8, cx * 0.7, 10, cx, cx, cx);
  grad.addColorStop(0, '#b8402c'); grad.addColorStop(1, '#4a110a');
  g.fillStyle = grad; g.fillRect(0, 0, size, size);
  g.strokeStyle = '#d8ad55'; g.lineWidth = size * 0.035;
  g.beginPath(); g.arc(cx, cx, cx * 0.92, 0, Math.PI * 2); g.stroke();
  g.lineWidth = size * 0.012;
  g.beginPath(); g.arc(cx, cx, cx * 0.78, 0, Math.PI * 2); g.stroke();
  // swirling cloud spiral motif
  g.lineWidth = size * 0.022; g.lineCap = 'round';
  for (let k = 0; k < 3; k++) {
    g.save(); g.translate(cx, cx); g.rotate((k * Math.PI * 2) / 3);
    g.beginPath();
    for (let t = 0; t < 3.6; t += 0.05) {
      const r = cx * 0.06 + t * cx * 0.15;
      const x = Math.cos(t) * r * 0.9 + cx * 0.1, y = Math.sin(t) * r * 0.9;
      t === 0 ? g.moveTo(x, y) : g.lineTo(x, y);
    }
    g.stroke(); g.restore();
  }
  g.fillStyle = '#f0cf7a';
  for (let i = 0; i < 16; i++) { // studs
    const a = (i / 16) * Math.PI * 2;
    g.beginPath(); g.arc(cx + Math.cos(a) * cx * 0.85, cx + Math.sin(a) * cx * 0.85, size * 0.014, 0, Math.PI * 2); g.fill();
  }
  return tex(c);
}

export function shieldWestern({ size = 512 } = {}) {
  const [c, g] = canvas(size);
  g.fillStyle = '#1d3566'; g.fillRect(0, 0, size, size);
  const n = makeNoise(77);
  noiseImage(g, size, size, (x, y, r, gg, b) => { const k = 0.85 + fbm(n, x / 30, y / 30, 3) * 0.3; return [r * k, gg * k, b * k]; });
  // chevron
  g.fillStyle = '#d8b25a';
  g.beginPath(); g.moveTo(0, size * 0.62); g.lineTo(size / 2, size * 0.32); g.lineTo(size, size * 0.62);
  g.lineTo(size, size * 0.74); g.lineTo(size / 2, size * 0.44); g.lineTo(0, size * 0.74); g.closePath(); g.fill();
  // three stars
  const star = (x, y, r) => {
    g.beginPath();
    for (let i = 0; i < 10; i++) {
      const a = -Math.PI / 2 + (i * Math.PI) / 5, rr = i % 2 ? r * 0.45 : r;
      g.lineTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr);
    }
    g.closePath(); g.fill();
  };
  g.fillStyle = '#ece4cf';
  star(size * 0.3, size * 0.2, size * 0.07); star(size * 0.7, size * 0.2, size * 0.07); star(size * 0.5, size * 0.82, size * 0.08);
  g.strokeStyle = '#c9a14a'; g.lineWidth = size * 0.04; g.strokeRect(0, 0, size, size);
  return tex(c);
}

/** Silk banner with a large calligraphic glyph. */
export function banner({ w = 256, h = 768, color = '#8e1f16', glyph = '商', ink = '#f2d27e' } = {}) {
  const [c, g] = canvas(w, h);
  const grad = g.createLinearGradient(0, 0, w, 0);
  grad.addColorStop(0, shade(color, -0.25)); grad.addColorStop(0.5, color); grad.addColorStop(1, shade(color, -0.25));
  g.fillStyle = grad; g.fillRect(0, 0, w, h);
  g.strokeStyle = ink; g.lineWidth = 6; g.strokeRect(14, 14, w - 28, h - 28);
  g.lineWidth = 2; g.strokeRect(24, 24, w - 48, h - 48);
  g.fillStyle = ink; g.font = `${w * 0.62}px serif`; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillText(glyph, w / 2, h * 0.42);
  // fringe
  for (let x = 10; x < w - 10; x += 10) { g.fillRect(x, h - 22, 3, 22); }
  return tex(c, { repeat: [1, 1] });
}

export function stele({ w = 256, h = 512 } = {}) {
  const [c, g] = canvas(w, h);
  const n = makeNoise(91);
  noiseImage(g, w, h, (x, y) => { const k = 0.55 + fbm(n, x / 14, y / 14, 4) * 0.45; return [110 * k, 106 * k, 98 * k]; });
  g.fillStyle = 'rgba(25,20,15,0.65)'; g.font = `${w * 0.14}px serif`; g.textAlign = 'center';
  const glyphs = '天地玄黄宇宙洪荒日月盈昃辰宿列张寒来暑往秋收冬藏';
  for (let col = 0; col < 4; col++) for (let row = 0; row < 7; row++) {
    g.fillText(glyphs[(col * 7 + row) % glyphs.length], w * (0.2 + col * 0.2), h * (0.16 + row * 0.11));
  }
  return tex(c);
}

/** Soft round sprite used by particles. */
export function glowSprite(size = 64) {
  const [c, g] = canvas(size);
  const grad = g.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  grad.addColorStop(0, 'rgba(255,255,255,1)');
  grad.addColorStop(0.25, 'rgba(255,255,255,0.7)');
  grad.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = grad; g.fillRect(0, 0, size, size);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  created.add(t);
  return t;
}

export function shade(hex, amt) {
  const n = parseInt(hex.slice(1), 16);
  let r = (n >> 16) & 255, g = (n >> 8) & 255, b = n & 255;
  const f = (v) => Math.round(Math.min(255, Math.max(0, v + v * amt)));
  return `#${((1 << 24) | (f(r) << 16) | (f(g) << 8) | f(b)).toString(16).slice(1)}`;
}
