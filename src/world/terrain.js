// Heightfield terrain for the whole continent. A deterministic height function
// (zone styles, rivers, lakes, cities, border mountains) is baked into one grid
// that is used for BOTH rendering (chunked meshes with two levels of detail) and
// gameplay (bilinear sampling, bridge decks, water queries), so feet always
// match the visible ground.
import * as THREE from 'three';
import { mulberry32 } from '../utils.js';
import { WORLD_BOUNDS, ZONES, CITIES, RIVERS, LAKES, PLATEAUS } from '../logic/zones.js';
import { SEA_LEVEL, coastZ, cliffiness, ISLANDS, PLATEAU, CANYONS, BASINS, PILLARS, CLIFF_PATHS, FARMLAND, profile, prepLine, nearestOnLine } from '../logic/geography.js';

export const WORLD = {
  ...WORLD_BOUNDS,
  cell: 2.5,
  chunkCells: 64,                         // 160 m chunks
  town: { x: 0, z: 0, radius: 78, height: 2 },
  oasis: { x: 118, z: -112, radius: 24 },
};
WORLD.sizeX = WORLD.x1 - WORLD.x0; WORLD.sizeZ = WORLD.z1 - WORLD.z0;
WORLD.size = Math.max(WORLD.sizeX, WORLD.sizeZ);

// ---------------------------------------------------------------- noise
const perm = (() => {
  const r = mulberry32(1337), p = new Uint8Array(512), a = [...Array(256).keys()];
  for (let i = 255; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; }
  for (let i = 0; i < 512; i++) p[i] = a[i & 255];
  return p;
})();
const grad = (h, x, y) => { const g = h & 7; const u = g < 4 ? x : y, v = g < 4 ? y : x; return ((g & 1) ? -u : u) + ((g & 2) ? -2 * v : 2 * v); };
const fade = (t) => t * t * t * (t * (t * 6 - 15) + 10);
export function noise2(x, y) {
  const X = Math.floor(x) & 255, Y = Math.floor(y) & 255;
  x -= Math.floor(x); y -= Math.floor(y);
  const u = fade(x), v = fade(y);
  const a = perm[X] + Y, b = perm[X + 1] + Y;
  const l1 = grad(perm[a], x, y) + u * (grad(perm[b], x - 1, y) - grad(perm[a], x, y));
  const l2 = grad(perm[a + 1], x, y - 1) + u * (grad(perm[b + 1], x - 1, y - 1) - grad(perm[a + 1], x, y - 1));
  return (l1 + v * (l2 - l1)) * 0.25;
}
export function fbm(x, y, oct = 4) {
  let s = 0, a = 0.5, f = 1;
  for (let i = 0; i < oct; i++) { s += a * noise2(x * f, y * f); f *= 2.03; a *= 0.5; }
  return s;
}
export const smooth = (e0, e1, x) => { const t = Math.min(1, Math.max(0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t); };

// ---------------------------------------------------------------- styles
export const STYLES = ['steppe', 'meadow', 'desert', 'canyon', 'forest', 'darkforest', 'mountain', 'snow', 'swamp', 'volcanic', 'ruins', 'citadel', 'farmland', 'coast', 'island', 'jungle', 'ravine'];
const STYLE_COLORS = {
  steppe: ['#8f8c4a', '#9c8260'], meadow: ['#55772f', '#7a8c3e'], desert: ['#b48f5c', '#d3b27a'], canyon: ['#9a5a3c', '#c08055'],
  forest: ['#3d5a28', '#566f34'], darkforest: ['#3a3a2c', '#4f4a3a'], mountain: ['#6f6a5a', '#7d7c64'], snow: ['#dfe4ea', '#c9d0d8'],
  swamp: ['#454d2c', '#5a5a36'], volcanic: ['#2b2624', '#4a3328'], ruins: ['#ad9e7e', '#c2b190'], citadel: ['#c8b078', '#dcc690'],
  farmland: ['#6a8a36', '#8c9a48'], ravine: ['#a4603e', '#c48a5c'], coast: ['#7d8a4a', '#a39a68'], island: ['#c9b48a', '#6f8a3e'], jungle: ['#2f5a26', '#46702e'],
};
// Poly Haven terrain layers (see src/world/pbr.js TERRAIN_LAYERS):
// 0 grass, 1 steppe, 2 sand, 3 rock, 4 snow, 5 mud, 6 forest floor, 7 red soil.
const STYLE_LAYERS = {
  steppe: [[1, 0.8], [5, 0.2]], meadow: [[0, 0.85], [1, 0.15]], desert: [[2, 1]], canyon: [[7, 0.8], [2, 0.2]],
  forest: [[6, 0.6], [0, 0.4]], darkforest: [[6, 0.6], [5, 0.4]], mountain: [[1, 0.45], [3, 0.35], [5, 0.2]], snow: [[4, 1]],
  swamp: [[5, 0.6], [6, 0.4]], volcanic: [[5, 0.5], [3, 0.5]], ruins: [[2, 0.6], [1, 0.4]], citadel: [[2, 0.8], [7, 0.2]],
  farmland: [[0, 0.7], [1, 0.3]], ravine: [[7, 0.7], [2, 0.3]], coast: [[1, 0.5], [0, 0.3], [2, 0.2]], island: [[2, 0.5], [0, 0.5]], jungle: [[6, 0.5], [0, 0.5]],
  cityEast: [[2, 0.5], [5, 0.5]], cityWest: [[5, 0.4], [2, 0.3], [3, 0.3]],
};
const lerpLayers = (L, list, t) => { for (let i = 0; i < 8; i++) L[i] *= 1 - t; for (const [l, w] of list) L[l] += w * t; };
const lerpLayer = (L, l, t) => { for (let i = 0; i < 8; i++) L[i] *= 1 - t; L[l] += t; };
const SC = Object.fromEntries(Object.entries(STYLE_COLORS).map(([k, [a, b]]) => [k, [new THREE.Color(a), new THREE.Color(b)]]));

/** Zone style weights at a point (0..1 each, plus the west desert belt). */
export function styleWeights(x, z) {
  const out = {};
  for (const zn of ZONES) {
    if (zn.hidden) continue;
    const d = Math.hypot(x - zn.x, z - zn.z), w = smooth(zn.r * 1.35, zn.r * 0.7, d);
    if (w > 0) out[zn.style] = Math.max(out[zn.style] || 0, w);
  }
  const belt = smooth(-120, -260, x + fbm(z / 70, 3.1, 3) * 90 + fbm(z / 23, 7.7, 2) * 18); // the old desert west of Dunhuang (ragged edge)
  if (belt > 0) out.desert = Math.max(out.desert || 0, belt);
  return out;
}

export function dominantStyle(x, z) {
  const w = styleWeights(x, z); let best = 'steppe', bw = 0.35;
  for (const [k, v] of Object.entries(w)) if (v > bw) { bw = v; best = k; }
  return best;
}

function styleDelta(style, x, z, base) {
  switch (style) {
    case 'meadow': return fbm(x / 55 + 9, z / 55, 4) * 12 + 2;
    case 'desert': {
      const ridge = Math.sin(x * 0.04 + z * 0.012 + fbm(x / 70, z / 70, 3) * 4);
      return Math.pow(ridge * 0.5 + 0.5, 2.2) * 9 + fbm(x / 35, z / 35, 3) * 3;
    }
    case 'canyon': return Math.pow(Math.max(0, Math.abs(noise2(x / 95 + 4, z / 95)) * 2 - 0.2), 1.3) * 30 + fbm(x / 40, z / 40, 3) * 3;
    case 'forest': return fbm(x / 70, z / 70, 4) * 14 + 3;
    case 'darkforest': return fbm(x / 60 + 2, z / 60, 4) * 12 + 2;
    case 'mountain': return 10 + fbm(x / 85, z / 85, 5) * 26 + Math.abs(noise2(x / 40, z / 40)) * 8;
    case 'snow': return 18 + fbm(x / 95, z / 95, 5) * 30 + Math.abs(noise2(x / 45, z / 45)) * 10;
    case 'swamp': return -base * 0.8 + fbm(x / 28, z / 28, 3) * 2.2 - 0.6;
    case 'volcanic': return fbm(x / 60, z / 60, 4) * 12 + 3 + Math.pow(Math.abs(noise2(x / 30, z / 30)), 2) * 6;
    case 'ruins': return fbm(x / 80, z / 80, 3) * 5 + 1;
    case 'citadel': return 6 + fbm(x / 120, z / 120, 3) * 2;
    case 'farmland': return fbm(x / 120, z / 120, 3) * 4 + 1.5;
    case 'coast': return fbm(x / 70, z / 70, 4) * 8 + 2;
    case 'jungle': return fbm(x / 50, z / 50, 4) * 10 + 4;
    default: return 0;
  }
}

function cityMask(c, x, z) {
  const e = Math.max(Math.abs(x - c.x), Math.abs(z - c.z));
  return smooth(c.half + 34, c.half + 6, e);
}
const CITY_H = { dunhuang: 2, aurelion: 5 };

let lastWeights = null, lastWater = -Infinity;
const lastSouth = { sea: Infinity, plateau: 0, canyon: 0 };
/** Terrain height before water carving. */
function landHeight(x, z) {
  let h = fbm(x / 140, z / 140, 4) * 7 + 1.5;
  const base = h;
  h += fbm(x / 90 + 5, z / 90, 3) * 6; // steppe hills
  const w = styleWeights(x, z); lastWeights = w;
  let tw = 0;
  for (const k in w) tw += w[k];
  const norm = tw > 1 ? 1 / tw : 1;
  for (const k in w) h += styleDelta(k, x, z, base) * w[k] * norm - (fbm(x / 90 + 5, z / 90, 3) * 6) * w[k] * norm;
  // border mountains: the edge of the continent
  const e = Math.min(x - WORLD.x0, WORLD.x1 - x, z - WORLD.z0); // the south edge is open sea
  const bw = smooth(110, 25, e + fbm(x / 70, z / 70, 2) * 30);
  h += bw * (55 + fbm(x / 50, z / 50, 5) * 50 + Math.abs(noise2(x / 30, z / 30)) * 20);
  // plateaus (Pine Falls)
  for (const p of PLATEAUS) {
    const d = Math.hypot(x - p.x, z - p.z);
    h += p.h * smooth(p.r + 7, p.r - 1, d + fbm(x / 20, z / 20, 2) * 6);
  }
  // cities are flat
  for (const [id, c] of Object.entries(CITIES)) {
    const m = cityMask(c, x, z);
    if (m > 0) h = h * (1 - m) + CITY_H[id] * m;
  }
  if (z > 420) h = southHeight(x, z, h);
  return h;
}

// ---------------------------------------------------------------- the south: Great Ravine, coast, sea, islands
const CANYON_LINES = CANYONS.map((c) => ({ ...c, line: prepLine(c.pts) }));
const PATH_LINES = CLIFF_PATHS.map((p) => ({ ...p, line: prepLine(p.pts), h0: null, h1: null }));
let noPaths = false;
/** End heights of the cliff paths: the terrain without the paths at the first and last point. */
function pathEnds(p) {
  if (p.h0 === null) {
    noPaths = true;
    const [a, b] = [p.pts[0], p.pts[p.pts.length - 1]];
    p.h0 = landHeight(a[0], a[1]); p.h1 = landHeight(b[0], b[1]);
    noPaths = false;
  }
}
/** Terraced 0..1 ramp: flat ledges and steep scarps (layered canyon walls). */
function terrace(u, n = 4) {
  const s = Math.min(1, Math.max(0, u)) * n, k = Math.floor(s), f = s - k;
  return Math.min(1, (k + smooth(0.45, 0.85, f)) / n);
}
let lastSea = Infinity, lastPlateau = 0, lastCanyon = 0;
/** Plateau mask (0..1, terraced ragged edge). */
function plateauMask(x, z) {
  const dx = (x - PLATEAU.x) / PLATEAU.rx, dz = (z - PLATEAU.z) / PLATEAU.rz;
  const a = Math.atan2(dz, dx), r = Math.hypot(dx, dz) * (1 + fbm(Math.cos(a) * 2 + 7, Math.sin(a) * 2, 3) * 0.35) + fbm(x / 30, z / 30, 2) * 0.04;
  return terrace(smooth(1.0, 0.9, r), 3);
}
function southHeight(x, z, h) {
  lastPlateau = 0; lastCanyon = 0;
  // farmland: gentle, ploughable relief
  const fd = Math.hypot(x - FARMLAND.x, z - FARMLAND.z), fm = smooth(FARMLAND.r + 40, FARMLAND.r * 0.6, fd);
  if (fm > 0) h = h * (1 - fm * 0.75) + (3 + fbm(x / 110, z / 110, 3) * 3) * fm * 0.75;
  // plateau of the Great Ravine
  if (x > PLATEAU.x - PLATEAU.rx * 1.5 && x < PLATEAU.x + PLATEAU.rx * 1.5 && z > PLATEAU.z - PLATEAU.rz * 1.5 && z < PLATEAU.z + PLATEAU.rz * 1.5) {
    const pm = plateauMask(x, z);
    lastPlateau = pm;
    if (pm > 0) {
      // eroded table-land: dry ridged valleys and mesas between the canyons
      const rv = Math.pow(Math.max(0, 1 - Math.abs(noise2(x / 150 + 11, z / 150)) * 3.2), 2);
      const top = PLATEAU.h + fbm(x / 140, z / 140, 3) * 7 + fbm(x / 18, z / 18, 2) * 0.8 - 16 * terrace(rv, 3);
      h = Math.max(h, h * (1 - pm) + top * pm);
    }
    // canyons: flat floors and terraced walls
    const wn = fbm(x / 26 + 3, z / 26, 3);
    for (const c of CANYON_LINES) {
      const [bx0, bx1, bz0, bz1] = c.line.bbox, m = c.w * 1.4 + c.wall + 6;
      if (x < bx0 - m || x > bx1 + m || z < bz0 - m || z > bz1 + m) continue;
      const q = nearestOnLine(c.line, x, z);
      const w = c.w * (1 + fbm(q.t * 9 + c.w, 1.3, 2) * 0.5);
      if (q.d > w + c.wall * 1.2) continue;
      const f = profile(c.floor, q.t) + fbm(x / 12, z / 12, 2) * 0.35;
      const u = (q.d - w) / c.wall + wn * 0.22;
      const v = u <= 0 ? f : f + Math.max(0, h - f) * terrace(u, 4);
      if (v < h) { h = v; lastCanyon = Math.max(lastCanyon, 1 - Math.min(1, Math.max(0, u))); }
    }
    for (const b of BASINS) {
      const d = Math.hypot(x - b.x, z - b.z) + wn * 6;
      if (d > b.r + 34) continue;
      const v = b.h + Math.max(0, h - b.h) * terrace(smooth(b.r, b.r + 32, d), 3);
      if (v < h) { h = v; lastCanyon = Math.max(lastCanyon, 1 - smooth(b.r, b.r + 32, d)); }
    }
    for (const p of PILLARS) {
      const d = Math.hypot(x - p.x, z - p.z) + fbm(x / 6, z / 6, 2) * 1.6;
      if (d > p.r + 4) continue;
      h = Math.max(h, h + p.h * terrace(smooth(p.r + 2.5, p.r - 0.5, d), 3));
      lastCanyon = 1;
    }
    if (!noPaths) for (const p of PATH_LINES) {
      const [bx0, bx1, bz0, bz1] = p.line.bbox, m = p.w + 8;
      if (x < bx0 - m || x > bx1 + m || z < bz0 - m || z > bz1 + m) continue;
      const q = nearestOnLine(p.line, x, z);
      if (q.d > p.w + 6) continue;
      pathEnds(p);
      const ph = p.h0 + (p.h1 - p.h0) * q.t - 0.05;
      h = q.d < p.w ? ph : ph + (h - ph) * smooth(p.w, p.w + 6, q.d);
    }
  }
  // coast and sea
  const s = coastZ(x) + fbm(x / 60, 4.2, 3) * 26 + fbm(x / 14, 9.1, 2) * 4 - z;
  lastSea = s;
  if (s < 140) {
    const c = cliffiness(x);
    if (s >= 0) {
      const beach = -0.3 + s * 0.06;
      const hb = beach + (h - beach) * smooth(8, 110, s);
      const top = Math.max(h, 11 + fbm(x / 40, z / 40, 3) * 10);
      const hc = (top + (h - top) * smooth(40, 140, s)) * smooth(0, 7, s) + -5 * (1 - smooth(0, 7, s));
      h = hb * (1 - c) + hc * c;
    } else {
      const d = -s;
      const bed = -0.3 - d * 0.09 - Math.max(0, d - 60) * 0.06 + fbm(x / 50, z / 50, 3) * 2.5;
      h = Math.max(-34, bed * (1 - c) + (-5 - d * 0.16) * c);
    }
  }
  // islands
  for (const i of ISLANDS) {
    const dx = x - i.x, dz = z - i.z, d0 = Math.hypot(dx, dz);
    if (d0 > i.r * 1.6 + 40) continue;
    const a = Math.atan2(dz, dx), r = i.r * (1 + fbm(Math.cos(a) * 1.5 + i.x, Math.sin(a) * 1.5, 3) * 0.45);
    const t = 1 - d0 / r;
    let v;
    if (t < 0) v = -0.3 + t * r * 0.12; // shelf around the island
    else if (i.kind === 'rock') v = -0.3 + (i.h + 0.3) * terrace(smooth(0, 0.35, t), 3) + fbm(x / 8, z / 8, 2) * 1.5;
    else v = -0.3 + Math.min(1, t * 6) * 1.2 + (i.h - 1) * smooth(0.12, 0.85, t) + fbm(x / 24, z / 24, 3) * (i.kind === 'rocky' ? 5 : 2.5) * smooth(0.1, 0.4, t);
    if (v > h) { h = v; lastSea = Math.min(lastSea, -1); }
  }
  return h;
}
export const SOUTH = { plateauMask };

// ---------------------------------------------------------------- rivers (smoothed, meandering polylines with a descending water profile)
const riverData = RIVERS.map((r) => {
  const curve = new THREE.CatmullRomCurve3(r.pts.map(([x, z]) => new THREE.Vector3(x, 0, z)));
  const len = curve.getLength(), n = Math.max(8, Math.ceil(len / 14));
  const pts = [];
  const p = new THREE.Vector3(), t = new THREE.Vector3();
  for (let i = 0; i <= n; i++) {
    curve.getPointAt(i / n, p); curve.getTangentAt(i / n, t);
    const off = i === 0 || i === n ? 0 : fbm(p.x / 160, p.z / 160 + r.width, 2) * r.width * 1.4;
    pts.push([p.x - t.z * off, p.z + t.x * off]);
  }
  // water level: running minimum of the bank height downstream
  let lvl = Infinity;
  const levels = pts.map(([x, z]) => { lvl = Math.min(lvl, landHeight(x, z) - 0.9); return lvl; });
  // waterfalls: where the level drops more than 3 m between two points, the water
  // steps down at the steepest point of the ground instead of sloping
  const stepU = levels.map((l, i) => {
    if (i >= levels.length - 1 || l - levels[i + 1] <= 3) return null;
    let best = 0.5, bg = 0, prev = landHeight(pts[i][0], pts[i][1]);
    for (let k = 1; k <= 20; k++) {
      const u = k / 20, h = landHeight(pts[i][0] + (pts[i + 1][0] - pts[i][0]) * u, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * u);
      if (prev - h > bg) { bg = prev - h; best = u - 0.025; }
      prev = h;
    }
    return Math.min(0.9, Math.max(0.1, best));
  });
  let x0 = Infinity, x1 = -Infinity, z0 = Infinity, z1 = -Infinity;
  for (const [x, z] of pts) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); z0 = Math.min(z0, z); z1 = Math.max(z1, z); }
  const m = r.width / 2 + 16;
  return { ...r, pts, levels, stepU, bbox: [x0 - m, x1 + m, z0 - m, z1 + m] };
});
export const RIVER_DATA = riverData;

/** Nearest point on a river: { d, level, i, t } or null outside its banks' reach. */
function riverQuery(r, x, z) {
  const [bx0, bx1, bz0, bz1] = r.bbox;
  if (x < bx0 || x > bx1 || z < bz0 || z > bz1) return null;
  let best = Infinity, lv = 0;
  const P = r.pts;
  for (let i = 0; i < P.length - 1; i++) {
    const ax = P[i][0], az = P[i][1], dx = P[i + 1][0] - ax, dz = P[i + 1][1] - az;
    const L2 = dx * dx + dz * dz;
    const t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / L2));
    const ex = x - (ax + dx * t), ez = z - (az + dz * t), d2 = ex * ex + ez * ez;
    if (d2 < best) { best = d2; const su = r.stepU[i]; lv = r.levels[i] + (r.levels[i + 1] - r.levels[i]) * (su === null ? t : smooth(su - 0.03, su + 0.03, t)); }
  }
  return { d: Math.sqrt(best), level: lv };
}

const lakeLevels = new Map();
function lakeLevel(l) {
  if (!lakeLevels.has(l.id)) lakeLevels.set(l.id, landHeight(l.x, l.z) - 1.0);
  return lakeLevels.get(l.id);
}
const SWAMP = ZONES.find((z) => z.style === 'swamp');
export const SWAMP_LEVEL = 0.2;
let OASIS_LEVEL = -Infinity;

/** Raw analytic height (used to bake the grid). */
export function heightFn(x, z) {
  let h = landHeight(x, z);
  const lastSeaAt = z > 420 ? lastSea : Infinity, plat = z > 420 ? lastPlateau : 0, cany = z > 420 ? lastCanyon : 0;
  lastSouth.sea = lastSeaAt; lastSouth.plateau = plat; lastSouth.canyon = cany;
  let water = -Infinity;
  // Dunhuang oasis basin (kept from Phase 1)
  const od = Math.hypot(x - WORLD.oasis.x, z - WORLD.oasis.z);
  const om = smooth(WORLD.oasis.radius + 22, WORLD.oasis.radius, od);
  if (od < WORLD.oasis.radius + 12) water = OASIS_LEVEL;
  if (om > 0) { h -= om * 5.5 * smooth(WORLD.oasis.radius + 6, 0, od); h = h * (1 - om * 0.35) + om * 0.35 * 0.8; }
  for (const l of LAKES) {
    const d = Math.hypot(x - l.x, z - l.z);
    if (d > l.r + 14) continue;
    const lv = lakeLevel(l);
    if (d < l.r + 6) water = Math.max(water, lv);
    const bed = lv - Math.min(5, l.r * 0.25) * (1 - Math.min(1, d / l.r) ** 2);
    if (d < l.r) h = Math.min(h, bed);
    else h = Math.min(h, lv + 0.6 + (h - lv - 0.6) * smooth(l.r, l.r + 14, d));
  }
  for (const r of riverData) {
    const q = riverQuery(r, x, z);
    if (!q) continue;
    const hw = r.width / 2;
    if (q.d < hw + 3) water = Math.max(water, q.level);
    if (q.d < hw) h = Math.min(h, q.level - r.depth * (1 - (q.d / hw) ** 2) - 0.2);
    else if (q.d < hw + 14) h = Math.min(h, q.level + 0.5 + Math.max(0, h - q.level - 0.5) * smooth(hw, hw + 14, q.d));
  }
  if (SWAMP && Math.hypot(x - SWAMP.x, z - SWAMP.z) < SWAMP.r * 1.2) water = Math.max(water, SWAMP_LEVEL);
  if (z > 420 && lastSeaAt < 60) water = Math.max(water, SEA_LEVEL);
  lastWater = water;
  return h;
}

// ---------------------------------------------------------------- baked grid
export class Heightfield {
  constructor() {
    const { cell, x0, z0, sizeX, sizeZ } = WORLD;
    this.cell = cell; this.x0 = x0; this.z0 = z0;
    this.nx = Math.round(sizeX / cell); this.nz = Math.round(sizeZ / cell);
    this.W = this.nx + 1;
    this.h = new Float32Array((this.nx + 1) * (this.nz + 1));
    this.col = new Uint8Array((this.nx + 1) * (this.nz + 1) * 3);
    this.lw = new Uint8Array((this.nx + 1) * (this.nz + 1) * 8);   // terrain layer weights (0..255)
    const L = new Float32Array(8);
    this.water = new Float32Array((this.nx + 1) * (this.nz + 1));
    OASIS_LEVEL = heightFn(WORLD.oasis.x, WORLD.oasis.z) + 2.2;
    const c = new THREE.Color(), tmp = new THREE.Color();
    for (let j = 0; j <= this.nz; j++) for (let i = 0; i <= this.nx; i++) {
      const x = x0 + i * cell, z = z0 + j * cell, k = j * this.W + i;
      this.h[k] = heightFn(x, z); this.water[k] = lastWater;
      // base colour from the zone styles
      const v = fbm(x / 9, z / 9, 2) * 0.5 + 0.5;
      c.copy(SC.steppe[0]).lerp(SC.steppe[1], 0.35 + v * 0.3);
      const w = lastWeights;
      for (const s in w) c.lerp(tmp.copy(SC[s][0]).lerp(SC[s][1], v), w[s]);
      L.fill(0); lerpLayers(L, STYLE_LAYERS.steppe, 1);
      for (const s in w) lerpLayers(L, STYLE_LAYERS[s] || STYLE_LAYERS.steppe, w[s]);
      for (const [id, ci] of Object.entries(CITIES)) {
        const m = cityMask(ci, x, z);
        if (m > 0) { c.lerp(tmp.set(id === 'aurelion' ? '#a49a86' : '#9c8260'), m * 0.85); lerpLayers(L, id === 'aurelion' ? STYLE_LAYERS.cityWest : STYLE_LAYERS.cityEast, m * 0.85); }
      }
      // the south: layered canyon rock, beaches and sea bed
      const S = lastSouth, y = this.h[k];
      if (S.plateau > 0.02 || S.canyon > 0.02) {
        const m = Math.max(S.plateau, S.canyon);
        const band = Math.sin(y * 0.62 + fbm(x / 90, z / 90, 2) * 2.5) * 0.5 + 0.5, band2 = Math.sin(y * 1.7 + 1.3) * 0.5 + 0.5;
        tmp.copy(C_STRATA[0]).lerp(C_STRATA[1], band).lerp(band2 > 0.75 ? C_STRATA[2] : C_STRATA[3], band2 > 0.75 ? 0.6 : band2 * 0.25);
        c.lerp(tmp, m * 0.9);
        lerpLayers(L, [[7, 0.55], [3, 0.3], [2, 0.15]], m * 0.85);
      }
      if (S.sea < 40 && y < 3.2) {
        const b = smooth(3.2, 1.2, y) * smooth(40, 10, S.sea);
        c.lerp(y < -0.2 ? C_WETSAND : C_BEACH, b);
        lerpLayer(L, 2, b);
      }
      for (let l = 0; l < 8; l++) this.lw[k * 8 + l] = Math.round(Math.min(1, L[l]) * 255);
      this.col[k * 3] = c.r * 255; this.col[k * 3 + 1] = c.g * 255; this.col[k * 3 + 2] = c.b * 255;
    }
    this.decks = [];
    this.waterLevel = OASIS_LEVEL; // Dunhuang oasis
  }

  get half() { return -this.x0; }
  get res() { return this.nx; }

  /** Ground height only (ignores bridge decks). */
  ground(x, z) {
    const { cell } = this;
    let fx = (x - this.x0) / cell, fz = (z - this.z0) / cell;
    fx = Math.min(this.nx - 1e-4, Math.max(0, fx)); fz = Math.min(this.nz - 1e-4, Math.max(0, fz));
    const i = Math.floor(fx), j = Math.floor(fz), u = fx - i, v = fz - j;
    const W = this.W, H = this.h;
    const h00 = H[j * W + i], h10 = H[j * W + i + 1], h01 = H[(j + 1) * W + i], h11 = H[(j + 1) * W + i + 1];
    if (u + v <= 1) return h00 + (h10 - h00) * u + (h01 - h00) * v;
    return h11 + (h01 - h11) * (1 - u) + (h10 - h11) * (1 - v);
  }

  /** Walkable height: ground, or a bridge deck above it. */
  sample(x, z) {
    let g = this.ground(x, z);
    for (let i = 0; i < this.decks.length; i++) {
      const d = this.decks[i];
      const dx = x - d.x, dz = z - d.z;
      if (dx * dx + dz * dz > d.R2) continue;
      const lx = dx * d.cos - dz * d.sin, lz = dx * d.sin + dz * d.cos;
      if (Math.abs(lx) > d.hx || Math.abs(lz) > d.hz) continue;
      const t = lz / d.hz; // along the span
      const y = d.y0 + (d.y1 - d.y0) * (t * 0.5 + 0.5) + d.arch * (1 - t * t);
      if (y > g) g = y;
    }
    return g;
  }

  /** Bridge deck: centre, half width (hx), half length along local z (hz), yaw, end heights, arch. */
  addDeck(d) {
    this.decks.push({ ...d, cos: Math.cos(d.yaw), sin: Math.sin(d.yaw), R2: (d.hx * d.hx + d.hz * d.hz) + 1, arch: d.arch || 0 });
  }

  normal(x, z, out = new THREE.Vector3()) {
    const e = this.cell;
    return out.set(this.ground(x - e, z) - this.ground(x + e, z), 2 * e, this.ground(x, z - e) - this.ground(x, z + e)).normalize();
  }

  /** Water surface height at a point (from the baked grid), or -Infinity if there is no water. */
  waterAt(x, z) {
    const fx = (x - this.x0) / this.cell, fz = (z - this.z0) / this.cell;
    const i = Math.max(0, Math.min(this.nx - 1, Math.floor(fx))), j = Math.max(0, Math.min(this.nz - 1, Math.floor(fz)));
    const W = this.W, A = this.water;
    return Math.max(A[j * W + i], A[j * W + i + 1], A[(j + 1) * W + i], A[(j + 1) * W + i + 1]);
  }

  inBounds(x, z, pad = 0) { return x > WORLD.x0 + pad && x < WORLD.x1 - pad && z > WORLD.z0 + pad && z < WORLD.z1 - pad; }

  /** Final vertex colour (slope rock, snow line, wet banks) for grid vertex (i, j). */
  _vertexColor(i, j, c, n, L = null) {
    const k = j * this.W + i, x = this.x0 + i * this.cell, z = this.z0 + j * this.cell, y = this.h[k];
    c.setRGB(this.col[k * 3] / 255, this.col[k * 3 + 1] / 255, this.col[k * 3 + 2] / 255);
    const H = this.h, W = this.W, e = this.cell;
    const hl = H[j * W + Math.max(0, i - 1)], hr = H[j * W + Math.min(this.nx, i + 1)], hu = H[Math.max(0, j - 1) * W + i], hd = H[Math.min(this.nz, j + 1) * W + i];
    n.set(hl - hr, 2 * e, hu - hd).normalize();
    const slope = 1 - n.y, v = (this.col[k * 3] & 7) / 7;
    const water = this.water[k];
    if (L) for (let l = 0; l < 8; l++) L[l] = this.lw[k * 8 + l] / 255;
    if (water > -1e9) {
      const mud = smooth(1.2, -0.3, y - water), lush = smooth(3.5, 1.0, y - water) * (1 - smooth(1.0, 0.2, y - water)) * 0.6;
      c.lerp(C_MUD, mud); c.lerp(C_LUSH, lush);
      if (L) { lerpLayer(L, 5, mud); lerpLayer(L, 0, lush); }
    }
    const rock = smooth(0.2, 0.48, slope), snow = smooth(54, 68, y + v * 8) * smooth(0.55, 0.25, slope);
    c.lerp(C_ROCK, rock);
    c.lerp(C_SNOW, snow);
    if (L) {
      lerpLayer(L, 3, rock); lerpLayer(L, 4, snow);
      // drop faint layers so the shader samples only 2-3 textures per pixel
      let sum = 0;
      for (let l = 0; l < 8; l++) { if (L[l] < 0.06) L[l] = 0; sum += L[l]; }
      for (let l = 0; l < 8; l++) L[l] = sum > 0 ? L[l] / sum : (l === 1 ? 1 : 0);
    }
  }

  /** Geometry for chunk (ci, cj) at the given step (1 = full detail). */
  chunkGeometry(ci, cj, step) {
    const C = WORLD.chunkCells, i0 = ci * C, j0 = cj * C;
    const i1 = Math.min(this.nx, i0 + C), j1 = Math.min(this.nz, j0 + C);
    const cols = Math.floor((i1 - i0) / step) + 1, rows = Math.floor((j1 - j0) / step) + 1;
    // No skirts: full-detail chunks are stitched at their borders instead (see edgeH).
    const skirt = false;
    const vcount = cols * rows + (skirt ? 2 * (cols + rows) : 0);
    const pos = new Float32Array(vcount * 3), nor = new Float32Array(vcount * 3), col = new Float32Array(vcount * 3), uv = new Float32Array(vcount * 2);
    const sw0 = new Uint8Array(vcount * 4), sw1 = new Uint8Array(vcount * 4), L = new Float32Array(8);
    const idx = [];
    const c = new THREE.Color(), n = new THREE.Vector3();
    let v = 0;
    // Border vertices of full-detail chunks follow the coarse LOD's straight edge
    // segments (every LOD_STEP cells), so neighbouring LODs always meet without cracks.
    const LOD_STEP = 4, H = this.h, W = this.W;
    const edgeH = (i, j) => {
      const onI = i === i0 || i === i1, onJ = j === j0 || j === j1;
      if (step !== 1 || onI === onJ) return H[j * W + i];          // interior or corner
      if (onI) { const ja = j0 + Math.floor((j - j0) / LOD_STEP) * LOD_STEP, jb = Math.min(j1, ja + LOD_STEP); const t = jb > ja ? (j - ja) / (jb - ja) : 0; return H[ja * W + i] * (1 - t) + H[jb * W + i] * t; }
      const ia = i0 + Math.floor((i - i0) / LOD_STEP) * LOD_STEP, ib = Math.min(i1, ia + LOD_STEP); const t = ib > ia ? (i - ia) / (ib - ia) : 0;
      return H[j * W + ia] * (1 - t) + H[j * W + ib] * t;
    };
    const put = (i, j, drop) => {
      const x = this.x0 + i * this.cell, z = this.z0 + j * this.cell;
      pos[v * 3] = x; pos[v * 3 + 1] = edgeH(i, j) - drop; pos[v * 3 + 2] = z;
      this._vertexColor(i, j, c, n, L);
      for (let l = 0; l < 4; l++) { sw0[v * 4 + l] = Math.round(L[l] * 255); sw1[v * 4 + l] = Math.round(L[l + 4] * 255); }
      nor[v * 3] = n.x; nor[v * 3 + 1] = n.y; nor[v * 3 + 2] = n.z;
      col[v * 3] = c.r; col[v * 3 + 1] = c.g; col[v * 3 + 2] = c.b;
      uv[v * 2] = x / 4; uv[v * 2 + 1] = z / 4;
      return v++;
    };
    for (let r = 0; r < rows; r++) for (let q = 0; q < cols; q++) put(Math.min(i1, i0 + q * step), Math.min(j1, j0 + r * step), 0);
    for (let r = 0; r < rows - 1; r++) for (let q = 0; q < cols - 1; q++) {
      const a = r * cols + q, b = a + cols, d = a + 1, e = b + 1;
      idx.push(a, b, d, b, e, d);
    }
    if (skirt) { // vertical skirts hide cracks against full-detail neighbours
      const edge = (list) => {
        for (let k = 0; k < list.length - 1; k++) {
          const [a0, ia, ja] = list[k], [b0, ib, jb] = list[k + 1];
          const a1 = put(ia, ja, 4), b1 = put(ib, jb, 4);
          idx.push(a0, a1, b0, b0, a1, b1, a0, b0, a1, b0, b1, a1);
        }
      };
      const top = [], bot = [], left = [], right = [];
      for (let q = 0; q < cols; q++) { const i = Math.min(i1, i0 + q * step); top.push([q, i, j0]); bot.push([(rows - 1) * cols + q, i, Math.min(j1, j0 + (rows - 1) * step)]); }
      for (let r = 0; r < rows; r++) { const j = Math.min(j1, j0 + r * step); left.push([r * cols, i0, j]); right.push([r * cols + cols - 1, Math.min(i1, i0 + (cols - 1) * step), j]); }
      edge(top); edge(bot); edge(left); edge(right);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos.subarray(0, v * 3), 3));
    g.setAttribute('normal', new THREE.BufferAttribute(nor.subarray(0, v * 3), 3));
    g.setAttribute('color', new THREE.BufferAttribute(col.subarray(0, v * 3), 3));
    g.setAttribute('uv', new THREE.BufferAttribute(uv.subarray(0, v * 2), 2));
    g.setAttribute('aSplat0', new THREE.BufferAttribute(sw0.subarray(0, v * 4), 4, true));
    g.setAttribute('aSplat1', new THREE.BufferAttribute(sw1.subarray(0, v * 4), 4, true));
    g.setIndex(idx);
    g.computeBoundingSphere();
    return g;
  }

  /**
   * Chunked terrain with two LODs, streamed around the focus point: every chunk
   * has a coarse mesh (built up front, shown out to the view distance); the
   * full-detail mesh is built when the player comes near and released again when
   * they leave, so the world can grow without holding it all at full detail.
   */
  buildMesh(detailMap) {
    const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, map: detailMap, metalness: 0 });
    const group = new THREE.Group(); group.name = 'terrain';
    const C = WORLD.chunkCells, chunks = [];
    const ncx = Math.ceil(this.nx / C), ncz = Math.ceil(this.nz / C);
    for (let cj = 0; cj < ncz; cj++) for (let ci = 0; ci < ncx; ci++) {
      const far = new THREE.Mesh(this.chunkGeometry(ci, cj, 4), mat);
      far.receiveShadow = true; far.visible = false;
      group.add(far);
      const cx = this.x0 + (ci + 0.5) * C * this.cell, cz = this.z0 + (cj + 0.5) * C * this.cell;
      chunks.push({ ci, cj, near: null, far, cx, cz });
    }
    const half = C * this.cell * 0.5;
    const NEAR = 170, RELEASE = 260;
    group.userData.chunks = chunks;
    group.userData.material = mat;
    group.userData.stats = () => ({ chunks: chunks.length, near: chunks.filter((c) => c.near).length, nearVisible: chunks.filter((c) => c.near?.visible).length, farVisible: chunks.filter((c) => c.far.visible).length });
    /** Distance-based LOD, streaming and culling around the focus point. At most `budget` new full-detail chunks per call. */
    group.userData.updateLod = (p, viewDist = 520, budget = 2) => {
      const want = [];
      for (const ch of chunks) {
        const dx = Math.max(0, Math.abs(p.x - ch.cx) - half), dz = Math.max(0, Math.abs(p.z - ch.cz) - half);
        const d = Math.hypot(dx, dz);
        ch.d = d;
        if (d < NEAR && !ch.near) want.push(ch);
        if (d > RELEASE && ch.near) { group.remove(ch.near); ch.near.geometry.dispose(); ch.near = null; }
      }
      want.sort((a, b) => a.d - b.d);
      for (const ch of want.slice(0, budget)) {
        ch.near = new THREE.Mesh(this.chunkGeometry(ch.ci, ch.cj, 1), mat);
        ch.near.receiveShadow = true;
        group.add(ch.near);
      }
      for (const ch of chunks) {
        const nearOk = !!ch.near && ch.d < NEAR;
        if (ch.near) ch.near.visible = nearOk;
        ch.far.visible = !nearOk && ch.d < viewDist;
      }
    };
    return group;
  }
}
const C_STRATA = ['#a4573a', '#c98c5c', '#e0c79e', '#6e4130'].map((c) => new THREE.Color(c));
const C_BEACH = new THREE.Color('#d9c79a'), C_WETSAND = new THREE.Color('#9c8b66');
const C_MUD = new THREE.Color('#5d4c36'), C_LUSH = new THREE.Color('#4f7a3a'), C_ROCK = new THREE.Color('#7b7068'), C_SNOW = new THREE.Color('#eceef2');

/** Greyscale tiling grain texture multiplied over the vertex colours (uv = world metres / 4). */
export function detailTexture(size = 256) {
  const c = document.createElement('canvas'); c.width = c.height = size;
  const g = c.getContext('2d');
  const img = g.createImageData(size, size);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    // tileable: sample noise on a torus
    const a = (x / size) * Math.PI * 2, b = (y / size) * Math.PI * 2;
    const n = fbm(Math.cos(a) * 3 + 10, Math.sin(a) * 3 + Math.cos(b) * 3 + Math.sin(b) * 0.5, 4);
    const grain = (Math.sin(x * 12.9898 + y * 78.233) * 43758.5453) % 1;
    const v = 200 + n * 60 + Math.abs(grain) * 30;
    const i = (y * size + x) * 4;
    img.data[i] = img.data[i + 1] = img.data[i + 2] = Math.min(255, v); img.data[i + 3] = 255;
  }
  g.putImageData(img, 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}
