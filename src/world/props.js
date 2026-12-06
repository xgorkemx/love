// Procedural world props: adobe houses, market stalls, rammed-earth walls,
// palms, rocks, camels, wells and cargo. Each builder can register colliders.
import * as THREE from 'three';
import * as T from '../textures.js';
import { mulberry32 } from '../utils.js';
import { mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
import { lumpy } from './vegetation.js';

const shadow = (m, cast = true, receive = true) => { m.castShadow = cast; m.receiveShadow = receive; return m; };

export function propMaterials() {
  const adobe = T.stoneBlocks({ size: 256, base: [196, 164, 122], seed: 101 });
  const earth = T.stoneTiles({ size: 256, tiles: 2, base: [176, 146, 104], seed: 103 });
  return {
    adobe: new THREE.MeshStandardMaterial({ map: adobe.map, bumpMap: adobe.bump, bumpScale: 0.8, roughness: 0.95 }),
    rammed: new THREE.MeshStandardMaterial({ map: earth.map, bumpMap: earth.bump, bumpScale: 1, roughness: 1, color: '#e8d6b8' }),
    wood: new THREE.MeshStandardMaterial({ map: T.wood({ color: [104, 72, 44], seed: 105 }), roughness: 0.8 }),
    darkWood: new THREE.MeshStandardMaterial({ map: T.wood({ color: [62, 40, 26], seed: 106 }), roughness: 0.85 }),
    clothR: new THREE.MeshStandardMaterial({ map: T.fabric({ color: [150, 40, 30], trim: '#e0b860', seed: 107 }), roughness: 0.9, side: THREE.DoubleSide }),
    clothB: new THREE.MeshStandardMaterial({ map: T.fabric({ color: [40, 70, 120], trim: '#e0b860', seed: 108 }), roughness: 0.9, side: THREE.DoubleSide }),
    clothG: new THREE.MeshStandardMaterial({ map: T.fabric({ color: [60, 110, 70], trim: '#e0b860', seed: 109 }), roughness: 0.9, side: THREE.DoubleSide }),
    clothY: new THREE.MeshStandardMaterial({ map: T.fabric({ color: [200, 150, 60], trim: '#7a2a1a', seed: 110 }), roughness: 0.9, side: THREE.DoubleSide }),
    rock: new THREE.MeshStandardMaterial({ color: '#8a7e70', roughness: 0.95 }),
    camel: new THREE.MeshStandardMaterial({ color: '#b58a58', roughness: 0.95 }),
    camelDark: new THREE.MeshStandardMaterial({ color: '#6a4a2c', roughness: 0.9 }),
    sack: new THREE.MeshStandardMaterial({ color: '#c8b48a', roughness: 1 }),
    pot: new THREE.MeshStandardMaterial({ color: '#a2552e', roughness: 0.7 }),
    palmTrunk: new THREE.MeshStandardMaterial({ map: T.wood({ color: [120, 92, 60], seed: 111, repeat: [1, 6] }), roughness: 0.95 }),
    palmLeaf: new THREE.MeshStandardMaterial({ color: '#4f7f3a', roughness: 0.8, side: THREE.DoubleSide }),
    water: new THREE.MeshStandardMaterial({ color: '#2f6a78', roughness: 0.08, metalness: 0.1, transparent: true, opacity: 0.82, envMapIntensity: 1.4 }),
  };
}

/** Flat-roofed adobe house with parapet, wooden beams and a door. */
export function adobeHouse(P, M, { w = 7, d = 6, h = 4, seed = 1, tiled = false } = {}) {
  const r = mulberry32(seed);
  const g = new THREE.Group();
  const body = shadow(new THREE.Mesh(new THREE.BoxGeometry(w, h, d), P.adobe)); body.position.y = h / 2; g.add(body);
  const par = shadow(new THREE.Mesh(new THREE.BoxGeometry(w + 0.3, 0.5, d + 0.3), P.adobe)); par.position.y = h + 0.25; g.add(par);
  // beam ends poking out under the roof
  for (let i = 0; i < Math.floor(w / 1.2); i++) {
    const b = shadow(new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.18, d + 0.8), P.darkWood), true, false);
    b.position.set(-w / 2 + 0.6 + i * 1.2, h - 0.35, 0); g.add(b);
  }
  const door = new THREE.Mesh(new THREE.BoxGeometry(1.3, 2.2, 0.12), P.darkWood); door.position.set((r() - 0.5) * (w - 3), 1.1, d / 2 + 0.02); g.add(door);
  const lintel = new THREE.Mesh(new THREE.BoxGeometry(1.7, 0.2, 0.3), P.wood); lintel.position.set(door.position.x, 2.3, d / 2 + 0.1); g.add(lintel);
  const winMat = r() < 0.4 ? (P._winLit ||= new THREE.MeshStandardMaterial({ color: '#1d140c', emissive: '#ffa24a', emissiveIntensity: 0.5 })) : (P._winDark ||= new THREE.MeshStandardMaterial({ color: '#1d140c' }));
  for (let i = 0; i < 2; i++) {
    const wx = (i ? 1 : -1) * (w / 2 - 1.1);
    if (Math.abs(wx - door.position.x) < 1.4) continue;
    const win = new THREE.Mesh(new THREE.PlaneGeometry(0.8, 0.8), winMat); win.position.set(wx, h * 0.62, d / 2 + 0.01); g.add(win);
  }
  if (tiled) { // a tiled pent roof gives some houses a richer silhouette
    const roofMat = (P._pentRoof ||= new THREE.MeshStandardMaterial({ map: T.roofTiles({ repeat: [3, 2] }), roughness: 0.6, side: THREE.DoubleSide }));
    const roof = shadow(new THREE.Mesh(new THREE.PlaneGeometry(w + 1.6, 2.2), roofMat)); roof.rotation.x = -Math.PI / 2 + 0.5; roof.position.set(0, h - 0.4, d / 2 + 0.75); g.add(roof);
  }
  if (r() < 0.6) { // rooftop clutter
    const pot = shadow(new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.25, 0.7, 10), P.pot)); pot.position.set(w * 0.25, h + 0.35, -d * 0.2); g.add(pot);
  }
  return g;
}

/** Market stall: wooden frame, counter, striped awning and wares. */
export function marketStall(P, { seed = 1 } = {}) {
  const r = mulberry32(seed);
  const g = new THREE.Group();
  const cloth = [P.clothR, P.clothB, P.clothG, P.clothY][Math.floor(r() * 4)];
  for (const [x, z] of [[-1.4, -0.9], [1.4, -0.9], [-1.4, 0.9], [1.4, 0.9]]) {
    const post = shadow(new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.08, 2.6, 6), P.wood)); post.position.set(x, 1.3, z); g.add(post);
  }
  const awning = shadow(new THREE.Mesh(new THREE.PlaneGeometry(3.4, 2.4, 4, 1), cloth)); awning.rotation.x = -Math.PI / 2 + 0.25; awning.position.set(0, 2.55, 0); g.add(awning);
  const counter = shadow(new THREE.Mesh(new THREE.BoxGeometry(2.8, 0.9, 0.8), P.wood)); counter.position.set(0, 0.45, 0.75); g.add(counter);
  const wares = [P.sack, P.pot, P.clothY, P.clothR];
  for (let i = 0; i < 5; i++) {
    const m = wares[Math.floor(r() * wares.length)];
    const item = shadow(new THREE.Mesh(i % 2 ? new THREE.SphereGeometry(0.18, 8, 6) : new THREE.CylinderGeometry(0.16, 0.2, 0.32, 8), m));
    item.position.set(-1.1 + i * 0.55, 1.05, 0.75); g.add(item);
  }
  for (let i = 0; i < 3; i++) { const s = shadow(new THREE.Mesh(new THREE.SphereGeometry(0.35, 8, 6), P.sack)); s.scale.y = 0.8; s.position.set(-1 + i * 0.9, 0.28, -0.5); g.add(s); }
  return g;
}

/** Rammed-earth wall segment with crenellations along local x. */
export function wallSegment(P, length, { h = 7, thick = 3 } = {}) {
  const g = new THREE.Group();
  const body = shadow(new THREE.Mesh(new THREE.BoxGeometry(length, h, thick), P.rammed)); body.position.y = h / 2;
  g.add(body);
  const n = Math.floor(length / 2.2);
  const merlon = new THREE.BoxGeometry(1.1, 1, thick * 0.4);
  const merlons = new THREE.InstancedMesh(merlon, P.rammed, n * 2);
  const m = new THREE.Matrix4();
  for (let i = 0; i < n; i++) {
    const x = -length / 2 + 1.1 + i * (length - 2.2) / Math.max(1, n - 1);
    m.makeTranslation(x, h + 0.5, thick * 0.3); merlons.setMatrixAt(i * 2, m);
    m.makeTranslation(x, h + 0.5, -thick * 0.3); merlons.setMatrixAt(i * 2 + 1, m);
  }
  shadow(merlons); g.add(merlons);
  return g;
}

export function watchTower(P, M, { h = 11, s = 5 } = {}) {
  const g = new THREE.Group();
  const body = shadow(new THREE.Mesh(new THREE.BoxGeometry(s, h, s), P.rammed)); body.position.y = h / 2; g.add(body);
  const deck = shadow(new THREE.Mesh(new THREE.BoxGeometry(s + 0.6, 0.4, s + 0.6), P.darkWood)); deck.position.y = h + 0.2; g.add(deck);
  for (const [x, z] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
    const p = shadow(new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.15, 2.6, 6), M.lacquer)); p.position.set(x * (s / 2 - 0.2), h + 1.5, z * (s / 2 - 0.2)); g.add(p);
  }
  return g;
}

/** Date palm: curved segmented trunk + drooping fronds. */
export function palm(P, { seed = 1, height = 7 } = {}) {
  const r = mulberry32(seed);
  const g = new THREE.Group();
  const lean = (r() - 0.5) * 0.5, leanDir = r() * Math.PI * 2;
  const pts = [];
  for (let i = 0; i <= 8; i++) { const t = i / 8; pts.push(new THREE.Vector3(Math.cos(leanDir) * lean * t * t * height, t * height, Math.sin(leanDir) * lean * t * t * height)); }
  const curve = new THREE.CatmullRomCurve3(pts);
  g.add(shadow(new THREE.Mesh(new THREE.TubeGeometry(curve, 12, 0.22, 7), P.palmTrunk)));
  const top = pts[8];
  const frondGeo = new THREE.PlaneGeometry(0.8, 3.4, 1, 6);
  const pos = frondGeo.attributes.position;
  for (let i = 0; i < pos.count; i++) { const y = pos.getY(i) + 1.7; pos.setZ(i, -Math.pow(y / 3.4, 2) * 1.6); pos.setX(i, pos.getX(i) * (1 - y / 4)); }
  frondGeo.translate(0, 1.7, 0); frondGeo.computeVertexNormals();
  for (let i = 0; i < 9; i++) {
    const f = shadow(new THREE.Mesh(frondGeo, P.palmLeaf), true, false);
    f.position.copy(top); f.rotation.set(-Math.PI / 2 + 0.6 + r() * 0.3, (i / 9) * Math.PI * 2 + r() * 0.3, 0, 'YXZ');
    g.add(f);
  }
  return g;
}

/** Organic boulder: subdivided icosphere pushed around by 3D noise, smooth-shaded. */
const rockCache = new Map();
export function rockGeometry(seed = 1, detail = 3, amp = 0.3) {
  const key = `${seed}|${detail}|${amp}`;
  if (rockCache.has(key)) return rockCache.get(key);
  const base = new THREE.IcosahedronGeometry(1, detail);
  for (const a of Object.keys(base.attributes)) if (a !== 'position') base.deleteAttribute(a);
  const g = mergeVertices(base, 1e-4);
  lumpy(g, amp, 1.3, seed * 2.9);
  const pa = g.attributes.position;           // flatten the underside so rocks sit on the ground
  for (let i = 0; i < pa.count; i++) if (pa.getY(i) < -0.35) pa.setY(i, -0.35 + (pa.getY(i) + 0.35) * 0.25);
  g.computeVertexNormals(); g.computeBoundingSphere();
  rockCache.set(key, g);
  return g;
}

/** Instanced rocks (one draw call). */
export function rockField(P, points, { seed = 5 } = {}) {
  const r = mulberry32(seed);
  const geo = rockGeometry(seed % 7 + 1, 2);
  const mesh = new THREE.InstancedMesh(geo, P.rock, points.length);
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), s = new THREE.Vector3(), p = new THREE.Vector3();
  points.forEach(([x, y, z, sc], i) => {
    q.setFromEuler(e.set(r() * 3, r() * 3, r() * 3));
    m.compose(p.set(x, y + sc * 0.2, z), q, s.set(sc * (0.8 + r() * 0.6), sc * (0.5 + r() * 0.4), sc * (0.8 + r() * 0.6)));
    mesh.setMatrixAt(i, m);
  });
  return shadow(mesh);
}

/** Instanced grass tufts (crossed blades) with a gentle wind sway in the vertex shader. */
export function grassField(points, color = '#7d9440') {
  // one tuft = several thin tapered blades with a dark-root → light-tip gradient
  const pos = [], cols = [], r0 = mulberry32(5);
  const root = new THREE.Color('#2f3d17'), tip = new THREE.Color('#d8d690');
  for (let b = 0; b < 9; b++) {
    const a = r0() * Math.PI * 2, d = r0() * 0.18, w = 0.035 + r0() * 0.03, hgt = 0.35 + r0() * 0.4;
    const bx = Math.cos(a) * d, bz = Math.sin(a) * d;
    const lean = 0.08 + r0() * 0.2, la = r0() * Math.PI * 2;
    const px = Math.cos(a + Math.PI / 2) * w, pz = Math.sin(a + Math.PI / 2) * w;
    pos.push(bx - px, 0, bz - pz, bx + px, 0, bz + pz, bx + Math.cos(la) * lean, hgt, bz + Math.sin(la) * lean);
    cols.push(root.r, root.g, root.b, root.r, root.g, root.b, tip.r, tip.g, tip.b);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('color', new THREE.Float32BufferAttribute(cols, 3));
  // normals point up so blades shade like the ground they grow from
  geo.setAttribute('normal', new THREE.Float32BufferAttribute(pos.map((_, i) => (i % 3 === 1 ? 1 : 0)), 3));
  const mat = new THREE.MeshStandardMaterial({ color, roughness: 0.95, side: THREE.DoubleSide, vertexColors: true });
  const uTime = { value: 0 };
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uTime = uTime;
    sh.vertexShader = 'uniform float uTime;\n' + sh.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      float sway = sin(uTime * 1.8 + instanceMatrix[3].x * 0.3 + instanceMatrix[3].z * 0.2) * 0.18 * position.y;
      transformed.x += sway; transformed.z += sway * 0.5;`);
  };
  const mesh = new THREE.InstancedMesh(geo, mat, points.length);
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0);
  const r = mulberry32(77);
  const col = new THREE.Color();
  points.forEach(([x, y, z], i) => {
    q.setFromAxisAngle(up, r() * Math.PI * 2);
    const sc = 0.8 + r() * 0.9;
    m.compose(p.set(x, y - 0.03, z), q, s.set(sc, sc * (0.8 + r() * 0.6), sc)); mesh.setMatrixAt(i, m);
    mesh.setColorAt(i, col.set('#ffffff').offsetHSL((r() - 0.5) * 0.05, 0, -r() * 0.25));
  });
  mesh.receiveShadow = true;
  mesh.userData.update = (t) => { uTime.value = t; };
  mesh.userData.baseCount = points.length;
  return mesh;
}

function mergeSimple(geos) {
  const g = new THREE.BufferGeometry();
  const pos = [], nor = [], uv = [], idx = [];
  let off = 0;
  for (const s of geos) {
    pos.push(...s.attributes.position.array); nor.push(...s.attributes.normal.array); uv.push(...s.attributes.uv.array);
    idx.push(...Array.from(s.index.array, (i) => i + off)); off += s.attributes.position.count;
  }
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  return g;
}

/** Resting two-hump camel with saddle packs (static decoration, gentle breathing). */
export function camel(P, { seed = 1 } = {}) {
  const r = mulberry32(seed);
  const g = new THREE.Group();
  const M = P.camel;
  const add = (geo, mat, pos, rot = [0, 0, 0], sc = [1, 1, 1]) => { const m = shadow(new THREE.Mesh(geo, mat)); m.position.set(...pos); m.rotation.set(...rot); m.scale.set(...sc); g.add(m); return m; };
  const body = add(new THREE.SphereGeometry(0.75, 16, 12), M, [0, 1.75, 0], [0, 0, 0], [1.5, 0.75, 0.7]);
  add(new THREE.SphereGeometry(0.42, 12, 10), M, [-0.45, 2.3, 0]);
  add(new THREE.SphereGeometry(0.4, 12, 10), M, [0.45, 2.28, 0]);
  add(new THREE.CylinderGeometry(0.16, 0.25, 1.3, 10), M, [1.35, 2.25, 0], [0, 0, -0.7]);
  const head = add(new THREE.SphereGeometry(0.22, 12, 10), M, [1.85, 2.75, 0], [0, 0, 0], [1.6, 0.9, 0.85]);
  add(new THREE.SphereGeometry(0.06, 6, 6), M, [1.75, 2.95, 0.12]); add(new THREE.SphereGeometry(0.06, 6, 6), M, [1.75, 2.95, -0.12]);
  for (const [x, z] of [[-0.7, 0.3], [-0.7, -0.3], [0.75, 0.3], [0.75, -0.3]]) {
    add(new THREE.CylinderGeometry(0.11, 0.08, 1.5, 8), M, [x, 0.75, z]);
    add(new THREE.CylinderGeometry(0.12, 0.13, 0.08, 8), P.camelDark, [x, 0.04, z]);
  }
  add(new THREE.CylinderGeometry(0.04, 0.02, 0.6, 6), P.camelDark, [-1.15, 1.6, 0], [0, 0, 0.4]);
  const cloth = [P.clothR, P.clothB, P.clothY][Math.floor(r() * 3)];
  add(new THREE.BoxGeometry(0.9, 0.06, 1.5), cloth, [0, 2.05, 0], [0, 0, 0]);
  for (const s of [-1, 1]) add(new THREE.BoxGeometry(0.7, 0.6, 0.35), P.sack, [0, 1.8, s * 0.72]);
  g.userData.update = (t) => { body.scale.y = 0.75 + Math.sin(t * 1.3 + seed) * 0.012; head.rotation.y = Math.sin(t * 0.4 + seed) * 0.3; };
  return g;
}

export function well(P, M) {
  const g = new THREE.Group();
  const ring = shadow(new THREE.Mesh(new THREE.CylinderGeometry(1.2, 1.3, 0.9, 20, 1, true), M.block)); ring.position.y = 0.45; ring.material = M.block; g.add(ring);
  const rim = shadow(new THREE.Mesh(new THREE.TorusGeometry(1.22, 0.12, 8, 24), M.block)); rim.rotation.x = Math.PI / 2; rim.position.y = 0.9; g.add(rim);
  const water = new THREE.Mesh(new THREE.CircleGeometry(1.15, 20), new THREE.MeshStandardMaterial({ color: '#1c3a40', roughness: 0.1 })); water.rotation.x = -Math.PI / 2; water.position.y = 0.3; g.add(water);
  for (const s of [-1, 1]) { const p = shadow(new THREE.Mesh(new THREE.BoxGeometry(0.2, 2.4, 0.2), P.wood)); p.position.set(s * 1.1, 1.2, 0); g.add(p); }
  const beam = shadow(new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 2.5, 8), P.wood)); beam.rotation.z = Math.PI / 2; beam.position.y = 2.3; g.add(beam);
  const roof = shadow(new THREE.Mesh(new THREE.ConeGeometry(1.8, 0.9, 4), M.roof)); roof.rotation.y = Math.PI / 4; roof.position.y = 2.9; g.add(roof);
  return g;
}

export function cargoPile(P, { seed = 1 } = {}) {
  const r = mulberry32(seed);
  const g = new THREE.Group();
  for (let i = 0; i < 6; i++) {
    const crate = r() < 0.5;
    const m = shadow(new THREE.Mesh(crate ? new THREE.BoxGeometry(0.9, 0.7, 0.7) : new THREE.CylinderGeometry(0.35, 0.35, 0.9, 10), crate ? P.wood : P.darkWood));
    m.position.set((r() - 0.5) * 2.4, crate ? 0.35 : 0.45, (r() - 0.5) * 1.8); m.rotation.y = r() * 3;
    g.add(m);
  }
  const top = shadow(new THREE.Mesh(new THREE.BoxGeometry(0.8, 0.6, 0.6), P.wood)); top.position.set(0, 1.0, 0); g.add(top);
  return g;
}
