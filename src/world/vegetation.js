// Vegetation: many tree and plant species, each a single vertex-coloured
// geometry drawn with one InstancedMesh per species per terrain chunk, swaying in
// the wind in the vertex shader. Placement depends on the zone style.
import * as THREE from 'three';
import { mergeGeometries, mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
import { mulberry32 } from '../utils.js';
import { WORLD, dominantStyle, fbm } from './terrain.js';
import { foliageSurface } from './pbr.js';

// ---------------------------------------------------------------- species geometry
// Cheap 3D value noise for organic, lumpy canopies, bark and rocks.
const h3 = (x, y, z) => { const v = Math.sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453; return v - Math.floor(v); };
export function vnoise(x, y, z) {
  const xi = Math.floor(x), yi = Math.floor(y), zi = Math.floor(z);
  const xf = x - xi, yf = y - yi, zf = z - zi, u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf), w = zf * zf * (3 - 2 * zf);
  const L = (a, b, t) => a + (b - a) * t;
  return L(L(L(h3(xi, yi, zi), h3(xi + 1, yi, zi), u), L(h3(xi, yi + 1, zi), h3(xi + 1, yi + 1, zi), u), v),
    L(L(h3(xi, yi, zi + 1), h3(xi + 1, yi, zi + 1), u), L(h3(xi, yi + 1, zi + 1), h3(xi + 1, yi + 1, zi + 1), u), v), w);
}
/** Push vertices of an indexed geometry in/out along their direction from the centre (relative amplitude). */
export function lumpy(g, amp, freq = 1.6, seed = 0) {
  if (!amp) return g;
  g.computeBoundingSphere();
  const c = g.boundingSphere.center, R = g.boundingSphere.radius, pa = g.attributes.position, d = new THREE.Vector3();
  for (let i = 0; i < pa.count; i++) {
    d.set(pa.getX(i) - c.x, pa.getY(i) - c.y, pa.getZ(i) - c.z);
    const x = pa.getX(i) * freq / R + seed, y = pa.getY(i) * freq / R + seed * 1.3, z = pa.getZ(i) * freq / R - seed;
    const n = (vnoise(x, y, z) - 0.5) * 2 + (vnoise(x * 2.7 + 5, y * 2.7, z * 2.7) - 0.5) * 0.7;
    const len = d.length() || 1;
    d.multiplyScalar(1 + n * amp * R / len);
    pa.setXYZ(i, c.x + d.x, c.y + d.y, c.z + d.z);
  }
  pa.needsUpdate = true;
  return g;
}
let partSeed = 0;
function part(geo, color, { pos = [0, 0, 0], rot = [0, 0, 0], scl = [1, 1, 1] } = {}) {
  const c = new THREE.Color(color);
  const tag = geo.userData;
  const bark = !!tag.bark && c.r > c.g * 1.05;           // brown/white trunks get bark; green stems do not
  for (const a of Object.keys(geo.attributes)) if (a !== 'position') geo.deleteAttribute(a);
  let g = mergeVertices(geo.index ? geo : geo, 1e-4);     // shared vertices → smooth normals, crack-free displacement
  lumpy(g, tag.lump || 0, tag.freq || 1.6, (partSeed++ % 17) * 3.7);
  const m = new THREE.Matrix4().compose(new THREE.Vector3(...pos), new THREE.Quaternion().setFromEuler(new THREE.Euler(...rot)), new THREE.Vector3(...scl));
  g.applyMatrix4(m);
  const n = g.attributes.position.count, arr = new Float32Array(n * 3), barkA = new Float32Array(n), pa = g.attributes.position;
  for (let i = 0; i < n; i++) {
    const k = 0.84 + vnoise(pa.getX(i) * 1.7, pa.getY(i) * 1.7, pa.getZ(i) * 1.7) * 0.3; // soft colour variation
    arr[i * 3] = c.r * k; arr[i * 3 + 1] = c.g * k; arr[i * 3 + 2] = c.b * k;
    barkA[i] = bark ? 1 : 0;
  }
  g.setAttribute('color', new THREE.BufferAttribute(arr, 3));
  g.setAttribute('aBark', new THREE.BufferAttribute(barkA, 1));
  return g;
}
const merge = (parts) => { const g = mergeGeometries(parts, false); g.computeVertexNormals(); g.computeBoundingSphere(); return g; };
const tagged = (geo, data) => { Object.assign(geo.userData, data); return geo; };
// trunks: more sides, a little gnarl; canopies: subdivided and lumpy; small parts stay simple
const Cyl = (rt, rb, h, s = 6) => tagged(new THREE.CylinderGeometry(rt, rb, h, s >= 6 ? s + 3 : s, s >= 6 ? 4 : 1), { bark: true, lump: s >= 6 ? 0.05 : 0, freq: 3 });
const Ico = (r, d = 0) => tagged(new THREE.IcosahedronGeometry(r, d + 1), { lump: r > 0.3 ? 0.2 : 0 });
const Cone = (r, h, s = 7) => tagged(new THREE.ConeGeometry(r, h, s >= 7 ? 12 : s, s >= 7 ? 3 : 1), { lump: s >= 7 ? 0.1 : 0, freq: 2.4 });

const SPECIES = {
  pine: () => merge([part(Cyl(0.16, 0.3, 3), '#4a3426', { pos: [0, 1.5, 0] }),
    ...[0, 1, 2, 3].map((i) => part(Cone(1.9 - i * 0.4, 2.0), '#2c4a36', { pos: [0, 2.4 + i * 1.05, 0] }))]),
  snowPine: () => merge([part(Cyl(0.16, 0.3, 3), '#4a3426', { pos: [0, 1.5, 0] }),
    ...[0, 1, 2, 3].flatMap((i) => [part(Cone(1.9 - i * 0.4, 2.0), '#2d4638', { pos: [0, 2.4 + i * 1.05, 0] }), part(Cone(1.5 - i * 0.33, 0.8), '#eef2f6', { pos: [0, 3.1 + i * 1.05, 0] })])]),
  oak: () => merge([part(Cyl(0.25, 0.42, 3.2), '#5a4030', { pos: [0, 1.6, 0] }),
    part(Cyl(0.08, 0.14, 1.6), '#5a4030', { pos: [0.6, 3.1, 0], rot: [0, 0, -0.8] }),
    part(Ico(1.9, 1), '#4d6e2c', { pos: [0, 4.4, 0], scl: [1.2, 0.85, 1.2] }), part(Ico(1.3, 1), '#5c7d34', { pos: [1.3, 3.9, 0.4] }),
    part(Ico(1.2, 1), '#45652a', { pos: [-1.1, 4.0, -0.5] }), part(Ico(1.1, 1), '#557a30', { pos: [0.2, 5.3, 0.7] })]),
  birch: () => merge([part(Cyl(0.1, 0.16, 5.5), '#e8e4da', { pos: [0, 2.75, 0] }),
    ...[0, 1, 2].map((i) => part(Ico(0.9 - i * 0.15, 1), '#8fae4a', { pos: [(i - 1) * 0.3, 4.2 + i * 1.0, (i % 2) * 0.3], scl: [1, 1.5, 1] }))]),
  willow: () => merge([part(Cyl(0.22, 0.4, 3), '#4f3d2c', { pos: [0, 1.5, 0] }),
    part(Ico(2.2, 1), '#7c9a48', { pos: [0, 4.0, 0], scl: [1.25, 0.7, 1.25] }),
    ...[0, 1, 2, 3, 4, 5].map((i) => { const a = i / 6 * Math.PI * 2; return part(Cone(0.9, 3.2, 5), '#6f8f40', { pos: [Math.cos(a) * 1.7, 2.6, Math.sin(a) * 1.7], rot: [Math.PI, 0, 0] }); })]),
  ancient: () => merge([part(Cyl(0.9, 1.6, 5, 8), '#4a3a2c', { pos: [0, 2.5, 0] }),
    ...[0, 1, 2, 3].map((i) => { const a = i * 1.7; return part(Cyl(0.18, 0.35, 3.5), '#4a3a2c', { pos: [Math.cos(a) * 1.2, 5.2, Math.sin(a) * 1.2], rot: [Math.sin(a) * 0.7, 0, -Math.cos(a) * 0.7] }); }),
    ...[0, 1, 2, 3, 4].map((i) => { const a = i * 1.3; return part(Ico(2.6, 1), i % 2 ? '#3f5d27' : '#4c6b2e', { pos: [Math.cos(a) * 2.6, 7.4 + (i % 2), Math.sin(a) * 2.6] }); }),
    part(Ico(3.2, 1), '#466529', { pos: [0, 8.6, 0] })]),
  deadTree: () => merge([part(Cyl(0.18, 0.32, 4.2), '#3b332c', { pos: [0, 2.1, 0] }),
    part(Cyl(0.05, 0.12, 2.2), '#3b332c', { pos: [0.7, 3.6, 0], rot: [0, 0, -0.9] }), part(Cyl(0.05, 0.1, 1.8), '#3b332c', { pos: [-0.6, 3.2, 0.2], rot: [0.3, 0, 0.9] }),
    part(Cyl(0.04, 0.09, 1.6), '#3b332c', { pos: [0.1, 4.6, -0.5], rot: [-0.7, 0, 0] })]),
  ashTree: () => merge([part(Cyl(0.2, 0.34, 4), '#2a2624', { pos: [0, 2, 0] }),
    ...[0, 1, 2].map((i) => part(Ico(1.3 - i * 0.2, 0), '#4a4a3c', { pos: [(i - 1) * 0.6, 4.2 + i * 0.6, (i % 2) * 0.5] }))]),
  bush: () => merge([part(Ico(0.8, 0), '#4f6e2e', { pos: [0, 0.5, 0], scl: [1.2, 0.8, 1.1] }), part(Ico(0.6, 0), '#5d7f36', { pos: [0.6, 0.45, 0.2] }), part(Ico(0.55, 0), '#476628', { pos: [-0.5, 0.4, -0.3] })]),
  dryBush: () => merge([part(Ico(0.6, 0), '#8a7a48', { pos: [0, 0.35, 0], scl: [1.2, 0.6, 1.1] }), part(Ico(0.45, 0), '#7a6a3c', { pos: [0.4, 0.3, 0.2] })]),
  flowers: () => merge([0, 1, 2, 3, 4, 5].flatMap((i) => { const a = i * 2.4, r = 0.25 + (i % 3) * 0.2, c = ['#e8d14a', '#e86a8a', '#f4f0f0', '#a68ae0'][i % 4];
    return [part(Cyl(0.015, 0.015, 0.4, 3), '#4f7a30', { pos: [Math.cos(a) * r, 0.2, Math.sin(a) * r] }), part(Ico(0.08, 0), c, { pos: [Math.cos(a) * r, 0.42, Math.sin(a) * r] })]; })),
  mushrooms: () => merge([0, 1, 2].flatMap((i) => [part(Cyl(0.05, 0.07, 0.3, 5), '#efe6d4', { pos: [i * 0.3 - 0.3, 0.15, (i % 2) * 0.25] }),
    part(new THREE.SphereGeometry(0.18, 7, 4, 0, Math.PI * 2, 0, Math.PI / 2), i === 1 ? '#c0392b' : '#a5713c', { pos: [i * 0.3 - 0.3, 0.28, (i % 2) * 0.25] })])),
  log: () => merge([part(Cyl(0.35, 0.4, 5, 8), '#5a4636', { pos: [0, 0.35, 0], rot: [0, 0, Math.PI / 2] }), part(Cyl(0.3, 0.3, 0.05, 8), '#a88a62', { pos: [2.5, 0.35, 0], rot: [0, 0, Math.PI / 2] }),
    part(Ico(0.3, 0), '#55793a', { pos: [0.6, 0.7, 0.1], scl: [1.4, 0.4, 1] })]),
  reeds: () => merge([0, 1, 2, 3, 4, 5, 6].map((i) => part(Cone(0.05, 1.6 + (i % 3) * 0.4, 3), i % 2 ? '#6d7a3a' : '#8a8a48', { pos: [Math.cos(i * 2.1) * 0.35, 0.8, Math.sin(i * 2.1) * 0.35], rot: [Math.cos(i) * 0.15, 0, Math.sin(i) * 0.15] }))),
  cactus: () => merge([part(Cyl(0.25, 0.28, 2.6, 7), '#5f7a3a', { pos: [0, 1.3, 0] }), part(Cyl(0.15, 0.15, 1, 6), '#5f7a3a', { pos: [0.45, 1.5, 0], rot: [0, 0, Math.PI / 2] }), part(Cyl(0.14, 0.14, 0.9, 6), '#5f7a3a', { pos: [0.75, 1.9, 0] })]),
  palm: () => merge([
    ...[0, 1, 2, 3, 4, 5].map((i) => part(Cyl(0.16 - i * 0.012, 0.19 - i * 0.012, 1.25), '#7a6248', { pos: [Math.sin(i * 0.28) * i * 0.18, 0.6 + i * 1.15, 0], rot: [0, 0, -0.06 - i * 0.03] })),
    ...[0, 1, 2, 3, 4, 5, 6].map((i) => { const a = i / 7 * Math.PI * 2; return part(Cone(0.42, 3.4, 4), i % 2 ? '#3f6e2a' : '#4f7f30', { pos: [1.05 + Math.cos(a) * 1.4, 6.9, Math.sin(a) * 1.4], rot: [Math.sin(a) * 1.9, 0, -Math.cos(a) * 1.9], scl: [1, 1, 0.25] }); }),
    part(Ico(0.32, 0), '#6a4a2a', { pos: [1.05, 6.8, 0] })]),
  fern: () => merge([0, 1, 2, 3, 4, 5, 6, 7].map((i) => { const a = i / 8 * Math.PI * 2; return part(Cone(0.18, 1.3, 3), i % 2 ? '#3a6a2a' : '#4c7a34', { pos: [Math.cos(a) * 0.45, 0.32, Math.sin(a) * 0.45], rot: [Math.sin(a) * 1.25, 0, -Math.cos(a) * 1.25], scl: [1, 1, 0.3] }); })),
  wheat: () => merge([0, 1, 2, 3, 4, 5, 6, 7, 8].map((i) => part(Cyl(0.012, 0.012, 1.0, 3), '#d8b860', { pos: [(i % 3 - 1) * 0.16, 0.5, (Math.floor(i / 3) - 1) * 0.16], rot: [Math.sin(i) * 0.12, 0, Math.cos(i * 1.7) * 0.12] })).concat([0, 1, 2, 3, 4, 5, 6, 7, 8].map((i) => part(Cyl(0.03, 0.02, 0.22, 4), '#e8c870', { pos: [(i % 3 - 1) * 0.16, 1.05, (Math.floor(i / 3) - 1) * 0.16] })))),
  cabbage: () => merge([part(Ico(0.22, 0), '#6a9a3a', { pos: [0, 0.18, 0], scl: [1, 0.75, 1] }), part(Ico(0.17, 0), '#8ab84a', { pos: [0, 0.27, 0] })]),
  corn: () => merge([part(Cyl(0.03, 0.04, 1.9, 4), '#7a9a3a', { pos: [0, 0.95, 0] }), ...[0, 1, 2, 3].map((i) => part(Cone(0.08, 0.9, 3), '#6a8a30', { pos: [Math.cos(i * 1.6) * 0.25, 0.7 + i * 0.3, Math.sin(i * 1.6) * 0.25], rot: [Math.sin(i * 1.6) * 1.1, 0, -Math.cos(i * 1.6) * 1.1], scl: [1, 1, 0.3] })), part(Cyl(0.05, 0.04, 0.3, 5), '#e8c84a', { pos: [0.08, 1.3, 0] })]),
  crystal: () => merge([0, 1, 2].map((i) => part(Cone(0.25, 1.4 - i * 0.3, 5), '#bfe4ff', { pos: [i * 0.3 - 0.3, 0.6, (i % 2) * 0.2], rot: [0, 0, (i - 1) * 0.3] }))),
};
const TREE = new Set(['pine', 'snowPine', 'oak', 'birch', 'willow', 'ancient', 'deadTree', 'ashTree', 'cactus', 'palm']);
const TRUNK_R = { pine: 0.35, snowPine: 0.35, oak: 0.45, birch: 0.2, willow: 0.45, ancient: 1.5, deadTree: 0.3, ashTree: 0.35, cactus: 0.3, palm: 0.25 };

// per style: [species, density per 100 m², scale range]
const MIX = {
  steppe: [['dryBush', 0.25], ['oak', 0.04], ['flowers', 0.08]],
  meadow: [['oak', 0.12], ['birch', 0.08], ['bush', 0.25], ['flowers', 0.6], ['log', 0.015], ['willow', 0.03]],
  desert: [['dryBush', 0.1], ['cactus', 0.03]],
  canyon: [['dryBush', 0.25], ['deadTree', 0.03], ['cactus', 0.02]],
  forest: [['pine', 0.55], ['oak', 0.12], ['ancient', 0.012], ['bush', 0.3], ['mushrooms', 0.08], ['log', 0.03], ['flowers', 0.1]],
  darkforest: [['ashTree', 0.45], ['deadTree', 0.2], ['mushrooms', 0.12], ['log', 0.04]],
  mountain: [['pine', 0.18], ['dryBush', 0.15], ['flowers', 0.05]],
  snow: [['snowPine', 0.22], ['crystal', 0.015]],
  swamp: [['willow', 0.18], ['deadTree', 0.12], ['reeds', 0.6], ['mushrooms', 0.1]],
  volcanic: [['deadTree', 0.06]],
  ruins: [['dryBush', 0.2], ['deadTree', 0.03], ['flowers', 0.05]],
  citadel: [['dryBush', 0.06]],
  farmland: [['oak', 0.025], ['bush', 0.1], ['flowers', 0.4], ['birch', 0.015]],
  coast: [['dryBush', 0.12], ['flowers', 0.12], ['palm', 0.025], ['bush', 0.08], ['oak', 0.02]],
  island: [['palm', 0.12], ['bush', 0.18], ['dryBush', 0.1], ['fern', 0.12], ['flowers', 0.08]],
  jungle: [['palm', 0.16], ['ancient', 0.025], ['oak', 0.22], ['bush', 0.45], ['fern', 0.6], ['mushrooms', 0.06], ['log', 0.03]],
  ravine: [['dryBush', 0.22], ['deadTree', 0.025], ['cactus', 0.012], ['flowers', 0.015]],
};
const GRASS = { meadow: ['#7d9440', 0.95], forest: ['#5d7a34', 0.6], swamp: ['#6a7038', 0.6], steppe: ['#9a9250', 0.35], mountain: ['#7f8a50', 0.6], farmland: ['#86a046', 0.7], coast: ['#8f9650', 0.45], island: ['#7f9a44', 0.5], jungle: ['#4f7a30', 0.8] };

let MAT = null;
const uTime = { value: 0 };
function material() {
  if (MAT) return MAT;
  MAT = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.9 });
  MAT.onBeforeCompile = (sh) => {
    sh.uniforms.uTime = uTime; sh.uniforms.uWind = WIND;
    sh.vertexShader = 'uniform float uTime; uniform float uWind;\n' + sh.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      float ph = instanceMatrix[3].x * 0.21 + instanceMatrix[3].z * 0.17;
      float sw = (sin(uTime * 1.3 + ph) * 0.6 + sin(uTime * 2.9 + ph * 1.7) * 0.25) * uWind * 0.035 * max(0.0, position.y - 1.0);
      transformed.x += sw; transformed.z += sw * 0.6;`);
  };
  return MAT;
}
export const WIND = { value: 1 }; // weather drives this

/** Poly Haven detail for every plant: bark texture on trunks, leafy normal/albedo detail on canopies. */
export function vegetationPBR(bark, leaf) { if (bark && leaf) foliageSurface(material(), bark, leaf); }

const geoCache = {};
const geo = (k) => (geoCache[k] ||= SPECIES[k]());

/**
 * Scatter vegetation over the world.
 * @param blocked (x, z) => true where nothing may grow (cities, roads, buildings, water)
 * @returns { group, update(p) }
 */
export function buildVegetation(hf, collision, blocked, grassField) {
  const group = new THREE.Group(); group.name = 'vegetation';
  const C = WORLD.chunkCells * WORLD.cell, chunks = [];
  const mat = material();
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), p = new THREE.Vector3(), s = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0), col = new THREE.Color();
  for (let cz = WORLD.z0; cz < WORLD.z1; cz += C) for (let cx = WORLD.x0; cx < WORLD.x1; cx += C) {
    const rnd = mulberry32(Math.floor(cx * 7 + cz * 13 + 99991));
    const lists = {}, grass = [];
    const tries = 900;
    for (let n = 0; n < tries; n++) {
      const x = cx + rnd() * C, z = cz + rnd() * C;
      if (!hf.inBounds(x, z, 30) || blocked(x, z)) continue;
      const y = hf.ground(x, z);
      if (hf.waterAt(x, z) > y - 0.4) {
        if (rnd() < 0.15 && hf.waterAt(x, z) < y + 0.8) (lists.reeds ||= []).push([x, y, z, 0.8 + rnd() * 0.5]);
        continue;
      }
      const nrm = hf.normal(x, z);
      if (nrm.y < 0.8 || y > 75 || y < 0.9) continue;
      const style = dominantStyle(x, z);
      const mix = MIX[style] || MIX.steppe;
      // clumping: forests are denser in noise-defined groves
      const grove = fbm(x / 60 + 3, z / 60, 2) * 0.5 + 0.75;
      const r = rnd() * 2.56; // 900 tries over 25 600 m² → one try ≈ 0.0352 × 100 m²
      let acc = 0;
      for (const [k, dens] of mix) {
        acc += dens * grove;
        if (r < acc) { (lists[k] ||= []).push([x, y, z, (k === 'ancient' ? 1.1 : 0.75) + rnd() * 0.5]); break; }
      }
      if (GRASS[style] && y > 1.4 && rnd() < GRASS[style][1]) grass.push([x, y, z, style]);
    }
    const g = new THREE.Group();
    const near = new THREE.Group();
    for (const [k, pts] of Object.entries(lists)) {
      const im = new THREE.InstancedMesh(geo(k), mat, pts.length);
      const tint = k === 'oak' || k === 'birch' ? 0.18 : 0.08;
      pts.forEach(([x, y, z, sc], i) => {
        q.setFromAxisAngle(up, rnd() * Math.PI * 2);
        m4.compose(p.set(x, y - 0.1, z), q, s.set(sc, sc * (0.85 + rnd() * 0.3), sc)); im.setMatrixAt(i, m4);
        // autumn / sun-bleached variation
        col.setRGB(1, 1, 1).lerp(col.clone().set(rnd() < 0.5 ? '#d8a040' : '#b0c070'), rnd() * tint); im.setColorAt(i, col);
        if (TREE.has(k)) collision.addCircle(x, z, TRUNK_R[k] * sc, 'tree');
      });
      im.castShadow = TREE.has(k); im.receiveShadow = true;
      im.computeBoundingSphere();
      (TREE.has(k) ? g : near).add(im);
    }
    if (grass.length && grassField) {
      const byStyle = {};
      for (const [x, y, z, st] of grass) (byStyle[st] ||= []).push([x, y, z]);
      for (const [st, pts] of Object.entries(byStyle)) {
        const gf = grassField(pts, GRASS[st][0]);
        near.add(gf);
      }
    }
    g.add(near);
    group.add(g);
    chunks.push({ g, near, cx: cx + C / 2, cz: cz + C / 2 });
  }
  const half = C / 2;
  return {
    group,
    update(pos, t) {
      uTime.value = t;
      for (const ch of chunks) {
        const d = Math.hypot(Math.max(0, Math.abs(pos.x - ch.cx) - half), Math.max(0, Math.abs(pos.z - ch.cz) - half));
        ch.g.visible = d < 360;
        ch.near.visible = d < 110;
      }
    },
  };
}
