// Heightfield terrain: deterministic height function baked into a grid that is
// used for BOTH the rendered mesh and gameplay collision (bilinear sampling),
// so the player's feet always match the visible ground.
import * as THREE from 'three';
import { mulberry32 } from '../utils.js';

export const WORLD = {
  size: 640,          // metres, square, centred on origin
  res: 256,           // grid cells per side
  town: { x: 0, z: 0, radius: 78, height: 2 },
  oasis: { x: 112, z: -26, radius: 24 },
  bound: 268,         // walkable radius
};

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
  return (l1 + v * (l2 - l1)) * 0.25; // ~[-1,1]
}
export function fbm(x, y, oct = 4) {
  let s = 0, a = 0.5, f = 1;
  for (let i = 0; i < oct; i++) { s += a * noise2(x * f, y * f); f *= 2.03; a *= 0.5; }
  return s;
}
const smooth = (e0, e1, x) => { const t = Math.min(1, Math.max(0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t); };

// ---------------------------------------------------------------- regional masks (also used for colouring and region names)
export function masks(x, z) {
  const r = Math.hypot(x, z);
  const desert = smooth(-70, -150, x + fbm(z / 90, 3.1, 2) * 30);
  const meadow = smooth(70, 140, x + fbm(z / 80, 7.7, 2) * 25) * (1 - desert);
  const mountain = smooth(200, 255, r + fbm(x / 60, z / 60, 2) * 25);
  const townD = Math.hypot(x - WORLD.town.x, z - WORLD.town.z);
  const town = smooth(WORLD.town.radius + 6, WORLD.town.radius - 10, townD);
  const oasisD = Math.hypot(x - WORLD.oasis.x, z - WORLD.oasis.z);
  const oasis = smooth(WORLD.oasis.radius + 22, WORLD.oasis.radius, oasisD);
  return { r, desert, meadow, mountain, town, oasis, oasisD, townD };
}

/** Raw analytic height (used to bake the grid). */
export function heightFn(x, z) {
  const m = masks(x, z);
  let h = fbm(x / 140, z / 140, 4) * 7 + 1.5;
  // desert: long wind-shaped dune ridges
  const ridge = Math.sin(x * 0.04 + z * 0.012 + fbm(x / 70, z / 70, 3) * 4);
  h += m.desert * (Math.pow(ridge * 0.5 + 0.5, 2.2) * 9 + fbm(x / 35, z / 35, 3) * 3);
  // meadows: rolling hills
  h += m.meadow * (fbm(x / 55 + 9, z / 55, 4) * 14 + 3);
  // mountains ring
  h += m.mountain * (38 + fbm(x / 40, z / 40, 5) * 34 + Math.abs(noise2(x / 25, z / 25)) * 14);
  // oasis basin
  h -= m.oasis * 5.5 * smooth(WORLD.oasis.radius + 6, 0, m.oasisD);
  h = h * (1 - m.oasis * 0.35) + m.oasis * 0.35 * 0.8;
  // town plateau
  h = h * (1 - m.town) + WORLD.town.height * m.town;
  return h;
}

/** Baked heightfield with bilinear sampling. */
export class Heightfield {
  constructor() {
    const { size, res } = WORLD;
    this.size = size; this.res = res; this.cell = size / res; this.half = size / 2;
    this.h = new Float32Array((res + 1) * (res + 1));
    for (let j = 0; j <= res; j++) for (let i = 0; i <= res; i++) {
      this.h[j * (res + 1) + i] = heightFn(-this.half + i * this.cell, -this.half + j * this.cell);
    }
    const c = masks(WORLD.oasis.x, WORLD.oasis.z);
    this.waterLevel = this.sample(WORLD.oasis.x, WORLD.oasis.z) + 2.2 + c.r * 0;
  }

  sample(x, z) {
    const { res, cell, half } = this;
    let fx = (x + half) / cell, fz = (z + half) / cell;
    fx = Math.min(res - 1e-4, Math.max(0, fx)); fz = Math.min(res - 1e-4, Math.max(0, fz));
    const i = Math.floor(fx), j = Math.floor(fz), u = fx - i, v = fz - j;
    const W = res + 1, H = this.h;
    // match PlaneGeometry triangulation (diagonal from (i,j+1) to (i+1,j))
    const h00 = H[j * W + i], h10 = H[j * W + i + 1], h01 = H[(j + 1) * W + i], h11 = H[(j + 1) * W + i + 1];
    if (u + v <= 1) return h00 + (h10 - h00) * u + (h01 - h00) * v;
    return h11 + (h01 - h11) * (1 - u) + (h10 - h11) * (1 - v);
  }

  normal(x, z, out = new THREE.Vector3()) {
    const e = this.cell;
    return out.set(this.sample(x - e, z) - this.sample(x + e, z), 2 * e, this.sample(x, z - e) - this.sample(x, z + e)).normalize();
  }

  /** Build the render mesh with vertex colours by biome / slope. */
  buildMesh(detailMap) {
    const { size, res } = this;
    const geo = new THREE.PlaneGeometry(size, size, res, res);
    geo.rotateX(-Math.PI / 2);
    const pos = geo.attributes.position;
    const cols = new Float32Array(pos.count * 3);
    const C = {
      sand: new THREE.Color('#cfae78'), sandDark: new THREE.Color('#b48f5c'),
      grass: new THREE.Color('#5b7a35'), grassDry: new THREE.Color('#8f8c4a'),
      earth: new THREE.Color('#9c8260'), rock: new THREE.Color('#7b7068'), snow: new THREE.Color('#eceef2'),
      oasis: new THREE.Color('#4f7a3a'), mud: new THREE.Color('#5d4c36'),
    };
    const c = new THREE.Color(), n = new THREE.Vector3();
    for (let k = 0; k < pos.count; k++) {
      const x = pos.getX(k), z = pos.getZ(k);
      // PlaneGeometry rows go from +z(top) after rotation? sample grid directly for exact match
      const y = this.sample(x, z);
      pos.setY(k, y);
      const m = masks(x, z);
      this.normal(x, z, n);
      const slope = 1 - n.y;
      const v = fbm(x / 9, z / 9, 2) * 0.5 + 0.5;
      c.copy(C.grassDry).lerp(C.earth, 0.35 + v * 0.3);                // steppe
      c.lerp(C.sandDark.clone().lerp(C.sand, v), m.desert);              // desert
      c.lerp(C.grass.clone().lerp(C.grassDry, v * 0.5), m.meadow);       // meadow
      c.lerp(C.earth.clone().lerp(C.sandDark, v * 0.4), m.town * 0.85);  // packed earth
      c.lerp(C.oasis, m.oasis * smooth(3, 0.5, y - this.waterLevel + 3)); // lush ring
      c.lerp(C.mud, m.oasis * smooth(0.6, -0.4, y - this.waterLevel));
      c.lerp(C.rock, Math.min(1, smooth(0.18, 0.45, slope) + m.mountain * 0.75));
      c.lerp(C.snow, smooth(48, 62, y + v * 6) * smooth(0.5, 0.25, slope));
      cols[k * 3] = c.r; cols[k * 3 + 1] = c.g; cols[k * 3 + 2] = c.b;
    }
    geo.setAttribute('color', new THREE.BufferAttribute(cols, 3));
    geo.computeVertexNormals();
    const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, map: detailMap, metalness: 0 });
    const mesh = new THREE.Mesh(geo, mat);
    mesh.receiveShadow = true;
    mesh.name = 'terrain';
    return mesh;
  }
}

/** Greyscale tiling grain texture multiplied over the vertex colours. */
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
  t.repeat.set(160, 160);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}
