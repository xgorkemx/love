// Reusable procedural building blocks for oriental-fantasy environments.
import * as THREE from 'three';
import * as T from '../textures.js';
import { mulberry32 } from '../utils.js';
import { createFireLight } from '../lighting.js';

/** Shared material palette (built once per environment). */
export function createMaterials() {
  const stone = T.stoneTiles({ size: 512, tiles: 4, base: [128, 120, 108], seed: 3, repeat: [1, 1] });
  const block = T.stoneBlocks({ size: 512, base: [150, 138, 120], seed: 17 });
  const roof = T.roofTiles({ repeat: [6, 6] });
  const roofGreen = T.roofTiles({ color: [40, 92, 74], seed: 23, repeat: [6, 6] });
  const brass = T.metal({ color: [190, 140, 70], seed: 4 });
  return {
    stone: new THREE.MeshStandardMaterial({ map: stone.map, bumpMap: stone.bump, bumpScale: 1.2, roughness: 0.82 }),
    block: new THREE.MeshStandardMaterial({ map: block.map, bumpMap: block.bump, bumpScale: 1.5, roughness: 0.9 }),
    darkStone: new THREE.MeshStandardMaterial({ color: '#6e675e', map: block.map, roughness: 0.9 }),
    lacquer: new THREE.MeshStandardMaterial({ map: T.lacquer({}), roughness: 0.38, metalness: 0.05 }),
    darkWood: new THREE.MeshStandardMaterial({ map: T.wood({ color: [70, 40, 24] }), roughness: 0.75 }),
    beam: new THREE.MeshStandardMaterial({ map: T.paintedBeam({ repeat: [2, 1] }), roughness: 0.6 }),
    roof: new THREE.MeshStandardMaterial({ map: roof, roughness: 0.55, metalness: 0.15, side: THREE.DoubleSide }),
    roofGreen: new THREE.MeshStandardMaterial({ map: roofGreen, roughness: 0.5, metalness: 0.2, side: THREE.DoubleSide }),
    gold: new THREE.MeshStandardMaterial({ color: '#d4a548', metalness: 1, roughness: 0.3 }),
    brass: new THREE.MeshStandardMaterial({ map: brass.map, roughnessMap: brass.rough, metalness: 0.95, roughness: 0.45 }),
    lanternRed: new THREE.MeshStandardMaterial({ color: '#d63c22', emissive: '#ff5a1e', emissiveIntensity: 1.6, roughness: 0.6 }),
    lanternGlow: new THREE.MeshBasicMaterial({ color: '#ffd08a' }),
    paper: new THREE.MeshStandardMaterial({ color: '#f3dcae', emissive: '#ffb860', emissiveIntensity: 1.2, roughness: 0.8 }),
  };
}

/**
 * Curved hip roof with upturned corners (the signature eave silhouette).
 * Built as a displaced grid so it shades smoothly.
 */
export function roofGeometry(w, d, h, { curl = 0.9, sag = 0.35, seg = 40, thickness = 0.18 } = {}) {
  const geo = new THREE.PlaneGeometry(w, d, seg, seg);
  geo.rotateX(-Math.PI / 2);
  const pos = geo.attributes.position;
  const hw = w / 2, hd = d / 2;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), z = pos.getZ(i);
    const u = Math.min(1, Math.abs(x) / hw), v = Math.min(1, Math.abs(z) / hd);
    // hip roof: ridge runs along x; slopes defined by distance to nearest edge
    const ridgeLen = Math.max(0, 1 - d / w);
    const ux = Math.max(0, (u - ridgeLen) / (1 - ridgeLen + 1e-6));
    const m = Math.min(1, Math.max(ux, v));
    let y = h * Math.pow(1 - m, 1 + sag);           // concave slope
    y += curl * Math.pow(Math.min(u, 1) * Math.min(v, 1), 3) * 1.4; // corner up-turn
    y += curl * 0.25 * Math.pow(m, 6);              // eave lip
    pos.setY(i, y);
  }
  geo.computeVertexNormals();
  // thickness: simple underside copy
  const under = geo.clone();
  under.translate(0, -thickness, 0);
  const merged = mergeTwo(geo, under);
  return merged;
}

function mergeTwo(a, b) {
  const g = new THREE.BufferGeometry();
  const pa = a.attributes.position.array, pb = b.attributes.position.array;
  const na = a.attributes.normal.array, nb = b.attributes.normal.array;
  const ua = a.attributes.uv.array, ub = b.attributes.uv.array;
  const ia = a.index.array, ib = b.index.array;
  const off = a.attributes.position.count;
  const pos = new Float32Array(pa.length + pb.length); pos.set(pa); pos.set(pb, pa.length);
  const nor = new Float32Array(na.length + nb.length); nor.set(na); nor.set(nb.map((v) => -v), na.length);
  const uv = new Float32Array(ua.length + ub.length); uv.set(ua); uv.set(ub, ua.length);
  const idx = new Uint32Array(ia.length + ib.length); idx.set(ia);
  for (let i = 0; i < ib.length; i += 3) { idx[ia.length + i] = ib[i] + off; idx[ia.length + i + 1] = ib[i + 2] + off; idx[ia.length + i + 2] = ib[i + 1] + off; }
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  g.setIndex(new THREE.BufferAttribute(idx, 1));
  return g;
}

function mesh(geo, mat, { cast = true, receive = true } = {}) {
  const m = new THREE.Mesh(geo, mat);
  m.castShadow = cast; m.receiveShadow = receive;
  return m;
}

/** Red lacquered column on a carved stone base with gold bands. */
export function column(M, height = 5, radius = 0.28) {
  const g = new THREE.Group();
  const base = mesh(new THREE.CylinderGeometry(radius * 1.7, radius * 1.9, 0.4, 16), M.darkStone);
  base.position.y = 0.2;
  const drum = mesh(new THREE.CylinderGeometry(radius * 1.35, radius * 1.6, 0.25, 16), M.block);
  drum.position.y = 0.52;
  const shaft = mesh(new THREE.CylinderGeometry(radius, radius * 1.05, height, 20), M.lacquer);
  shaft.position.y = 0.6 + height / 2;
  g.add(base, drum, shaft);
  for (const y of [0.85, height - 0.1, height + 0.25]) {
    const band = mesh(new THREE.CylinderGeometry(radius * 1.08, radius * 1.08, 0.1, 20), M.gold, { cast: false });
    band.position.y = y; g.add(band);
  }
  const cap = mesh(new THREE.BoxGeometry(radius * 3.2, 0.3, radius * 3.2), M.beam);
  cap.position.y = 0.6 + height + 0.15;
  g.add(cap);
  return g;
}

/** Simplified dougong bracket cluster above columns. */
function bracket(M, s = 1) {
  const g = new THREE.Group();
  for (let i = 0; i < 3; i++) {
    const w = (0.6 + i * 0.45) * s;
    const b = mesh(new THREE.BoxGeometry(w, 0.16 * s, 0.32 * s), M.beam, { cast: false });
    b.position.y = i * 0.18 * s;
    const b2 = b.clone(); b2.rotation.y = Math.PI / 2;
    g.add(b, b2);
  }
  return g;
}

/** Hall with columns, beams, walls, curved double roof. Footprint w x d. */
export function templeHall(M, { w = 14, d = 9, colH = 4.2, roofH = 3.2, tiers = 2, roofMat } = {}) {
  const g = new THREE.Group();
  const plat = mesh(new THREE.BoxGeometry(w + 3, 1.2, d + 3), M.block);
  plat.position.y = 0.6; g.add(plat);
  const platTop = mesh(new THREE.BoxGeometry(w + 3.2, 0.12, d + 3.2), M.stone);
  platTop.position.y = 1.26; g.add(platTop);
  // stairs (front)
  for (let i = 0; i < 6; i++) {
    const s = mesh(new THREE.BoxGeometry(w * 0.45, 0.2, 0.45), M.stone);
    s.position.set(0, 0.1 + i * 0.2, d / 2 + 1.5 + 2.4 - i * 0.42);
    g.add(s);
  }
  // balustrade posts
  for (const side of [-1, 1]) {
    for (let i = 0; i < 7; i++) {
      const p = mesh(new THREE.BoxGeometry(0.22, 0.75, 0.22), M.block);
      p.position.set(side * (w / 2 + 1.35), 1.6, -d / 2 - 1.2 + i * ((d + 2.4) / 6));
      g.add(p);
    }
  }
  const base = 1.3;
  // columns
  const cols = Math.round(w / 2.6);
  for (let i = 0; i <= cols; i++) {
    const x = -w / 2 + (i * w) / cols;
    for (const z of [-d / 2, d / 2]) {
      const c = column(M, colH, 0.26); c.position.set(x, base, z); g.add(c);
      const br = bracket(M, 0.9); br.position.set(x, base + colH + 0.75, z); g.add(br);
    }
  }
  // walls (inner, set back) with lattice windows emissive
  const wall = mesh(new THREE.BoxGeometry(w - 1, colH, d - 1.6), M.darkWood);
  wall.position.y = base + colH / 2 + 0.6; g.add(wall);
  const lattice = new THREE.MeshStandardMaterial({ color: '#2a1a0e', emissive: '#ffae55', emissiveIntensity: 0.9, roughness: 0.8 });
  for (let i = 0; i < 4; i++) {
    const win = mesh(new THREE.PlaneGeometry(1.5, 2.2), lattice, { cast: false });
    win.position.set(-w / 2 + 2.2 + i * ((w - 4.4) / 3), base + 2.6, (d - 1.6) / 2 + 0.01);
    g.add(win);
  }
  // door
  const door = mesh(new THREE.BoxGeometry(2.4, 3.2, 0.2), M.lacquer);
  door.position.set(0, base + 2.2, (d - 1.6) / 2 + 0.05); g.add(door);
  for (let r = 0; r < 5; r++) for (let c = 0; c < 4; c++) { // door studs
    const stud = mesh(new THREE.SphereGeometry(0.05, 8, 6), M.gold, { cast: false });
    stud.position.set(-0.9 + c * 0.6, base + 1.1 + r * 0.5, (d - 1.6) / 2 + 0.17); g.add(stud);
  }
  // main beam ring
  const beamY = base + colH + 0.6;
  for (const z of [-d / 2, d / 2]) { const b = mesh(new THREE.BoxGeometry(w + 0.6, 0.45, 0.4), M.beam); b.position.set(0, beamY + 0.25, z); g.add(b); }
  for (const x of [-w / 2, w / 2]) { const b = mesh(new THREE.BoxGeometry(0.4, 0.45, d + 0.6), M.beam); b.position.set(x, beamY + 0.25, 0); g.add(b); }
  // roofs
  let y = beamY + 0.9, rw = w + 4.5, rd = d + 4.5;
  for (let t = 0; t < tiers; t++) {
    const rh = t === tiers - 1 ? roofH : roofH * 0.55;
    const roof = mesh(roofGeometry(rw, rd, rh, { curl: 0.9 - t * 0.15 }), roofMat || M.roof);
    roof.position.y = y; g.add(roof);
    if (t < tiers - 1) {
      const upper = mesh(new THREE.BoxGeometry(rw * 0.62, 1.4, rd * 0.55), M.lacquer);
      upper.position.y = y + rh * 0.5 + 0.4; g.add(upper);
      y += rh * 0.6 + 1.2; rw *= 0.72; rd *= 0.68;
    } else {
      const ridge = mesh(new THREE.BoxGeometry(rw * Math.max(0.1, 1 - rd / rw) + 0.6, 0.35, 0.4), M.darkStone);
      ridge.position.y = y + rh + 0.1; g.add(ridge);
      for (const s of [-1, 1]) { // ridge-end ornaments
        const orn = mesh(new THREE.ConeGeometry(0.28, 0.9, 6), M.gold);
        orn.position.set(s * (rw * Math.max(0.1, 1 - rd / rw) / 2 + 0.3), y + rh + 0.55, 0);
        orn.rotation.z = -s * 0.5; g.add(orn);
      }
    }
  }
  return g;
}

/** Multi-tier pagoda tower. */
export function pagoda(M, { tiers = 7, base = 5, tierH = 2.1, roofMat } = {}) {
  const g = new THREE.Group();
  const plat = mesh(new THREE.CylinderGeometry(base * 0.95, base * 1.05, 1, 8), M.block);
  plat.position.y = 0.5; g.add(plat);
  let y = 1;
  for (let i = 0; i < tiers; i++) {
    const s = base * (1 - i * 0.085);
    const body = mesh(new THREE.CylinderGeometry(s * 0.48, s * 0.52, tierH, 8), i % 2 ? M.lacquer : M.darkWood);
    body.position.y = y + tierH / 2; g.add(body);
    const band = mesh(new THREE.CylinderGeometry(s * 0.55, s * 0.55, 0.25, 8), M.beam);
    band.position.y = y + tierH - 0.1; g.add(band);
    const roof = mesh(roofGeometry(s * 1.55, s * 1.55, 0.9, { curl: 0.6, seg: 24 }), roofMat || M.roofGreen);
    roof.position.y = y + tierH - 0.05; g.add(roof);
    y += tierH + 0.3;
  }
  const spire = mesh(new THREE.ConeGeometry(0.3, 4, 8), M.gold);
  spire.position.y = y + 2; g.add(spire);
  for (let i = 0; i < 5; i++) {
    const ring = mesh(new THREE.TorusGeometry(0.35 - i * 0.04, 0.06, 6, 16), M.gold);
    ring.rotation.x = Math.PI / 2; ring.position.y = y + 0.6 + i * 0.55; g.add(ring);
  }
  return g;
}

/** Ceremonial gateway (three bays, layered roof). */
export function gateway(M, { w = 12, h = 7 } = {}) {
  const g = new THREE.Group();
  for (const x of [-w / 2, -w / 6, w / 6, w / 2]) {
    const c = column(M, h, 0.32); c.position.x = x; g.add(c);
    const foot = mesh(new THREE.BoxGeometry(1.2, 1.1, 1.2), M.block); foot.position.set(x, 0.55, 0); g.add(foot);
  }
  const lintel = mesh(new THREE.BoxGeometry(w + 1.6, 0.6, 0.6), M.beam); lintel.position.y = h + 0.9; g.add(lintel);
  const lintel2 = mesh(new THREE.BoxGeometry(w * 0.6, 0.5, 0.5), M.beam); lintel2.position.y = h - 0.6; g.add(lintel2);
  const plaque = mesh(new THREE.BoxGeometry(2.4, 1.1, 0.15), new THREE.MeshStandardMaterial({ map: T.banner({ w: 512, h: 256, color: '#1f3e66', glyph: '玉門', ink: '#f2d27e' }), roughness: 0.5 }));
  plaque.position.set(0, h + 0.05, 0.3); g.add(plaque);
  const roofC = mesh(roofGeometry(w * 0.55, 2.6, 1.4, { curl: 0.7 }), M.roof); roofC.position.y = h + 1.3; g.add(roofC);
  for (const s of [-1, 1]) {
    const r = mesh(roofGeometry(w * 0.4, 2.2, 1.0, { curl: 0.7 }), M.roof);
    r.position.set(s * w * 0.36, h + 0.55, 0); g.add(r);
  }
  return g;
}

/** Stone lantern (toro). Light optional for performance. */
export function stoneLantern(M, { light = true, seed = 0 } = {}) {
  const g = new THREE.Group();
  const p = (geo, mat, y) => { const m = mesh(geo, mat); m.position.y = y; g.add(m); return m; };
  p(new THREE.CylinderGeometry(0.45, 0.55, 0.3, 6), M.block, 0.15);
  p(new THREE.CylinderGeometry(0.14, 0.18, 1.1, 8), M.block, 0.85);
  p(new THREE.CylinderGeometry(0.42, 0.3, 0.2, 6), M.block, 1.5);
  p(new THREE.BoxGeometry(0.5, 0.5, 0.5), M.paper, 1.85);
  p(new THREE.ConeGeometry(0.62, 0.45, 6), M.block, 2.32);
  p(new THREE.SphereGeometry(0.1, 8, 6), M.block, 2.6);
  if (light) {
    const l = createFireLight({ color: '#ffb766', intensity: 5, distance: 7, position: [0, 1.85, 0], seed });
    l.userData.optional = true; g.add(l);
  }
  return g;
}

/** Hanging red silk lantern with tassel; sways gently. */
export function hangingLantern(M, { seed = 0, light = false, rope = 1 } = {}) {
  const g = new THREE.Group();
  const pivot = new THREE.Group(); g.add(pivot);
  const r = mesh(new THREE.CylinderGeometry(0.012, 0.012, rope, 4), M.darkWood, { cast: false });
  r.position.y = -rope / 2; pivot.add(r);
  const body = mesh(new THREE.SphereGeometry(0.32, 16, 12), M.lanternRed, { cast: false });
  body.scale.set(1, 1.2, 1); body.position.y = -rope - 0.35; pivot.add(body);
  for (const y of [-rope - 0.02, -rope - 0.72]) {
    const cap = mesh(new THREE.CylinderGeometry(0.16, 0.16, 0.08, 12), M.gold, { cast: false });
    cap.position.y = y; pivot.add(cap);
  }
  const tassel = mesh(new THREE.CylinderGeometry(0.03, 0.07, 0.4, 8), M.lanternRed, { cast: false });
  tassel.position.y = -rope - 0.95; pivot.add(tassel);
  if (light) {
    const l = createFireLight({ color: '#ff7a3a', intensity: 4, distance: 6, position: [0, -rope - 0.35, 0], seed });
    l.userData.optional = true; pivot.add(l);
  }
  pivot.userData.update = (t) => { pivot.rotation.z = Math.sin(t * 0.8 + seed) * 0.05; pivot.rotation.x = Math.cos(t * 0.6 + seed) * 0.04; };
  return g;
}

/** Waving silk banner on a pole (vertex animation on CPU, low-res grid). */
export function bannerPole(M, { color = '#8e1f16', glyph = '商', height = 7, seed = 0, side = 1 } = {}) {
  const g = new THREE.Group();
  const pole = mesh(new THREE.CylinderGeometry(0.07, 0.09, height, 8), M.darkWood);
  pole.position.y = height / 2; g.add(pole);
  const top = mesh(new THREE.ConeGeometry(0.14, 0.5, 8), M.gold); top.position.y = height + 0.25; g.add(top);
  const arm = mesh(new THREE.CylinderGeometry(0.04, 0.04, 1.4, 6), M.darkWood); arm.rotation.z = Math.PI / 2; arm.position.set(side * 0.65, height - 0.25, 0); g.add(arm);
  const geo = new THREE.PlaneGeometry(1.2, 3.6, 8, 16);
  const mat = new THREE.MeshStandardMaterial({ map: T.banner({ color, glyph }), side: THREE.DoubleSide, roughness: 0.75 });
  const flag = mesh(geo, mat, { cast: true, receive: false });
  flag.position.set(side * 0.7, height - 0.25 - 1.8, 0); g.add(flag);
  const base = geo.attributes.position.array.slice();
  flag.userData.update = (t) => {
    const p = geo.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const x = base[i * 3], y = base[i * 3 + 1];
      const k = (1.8 - y) / 3.6; // more motion at the bottom
      p.setZ(i, Math.sin(t * 2 + y * 1.6 + seed + x) * 0.18 * k + Math.sin(t * 3.3 + x * 4) * 0.04 * k);
    }
    p.needsUpdate = true; geo.computeVertexNormals();
  };
  return g;
}

/** Instanced stylised pines and blossom trees. */
export function trees(positions, { kind = 'pine', seed = 1 } = {}) {
  const g = new THREE.Group();
  const rnd = mulberry32(seed);
  const n = positions.length;
  const trunkMat = new THREE.MeshStandardMaterial({ map: T.wood({ color: [72, 52, 38], seed: 33, repeat: [1, 3] }), roughness: 0.95 });
  trunkMat.name = 'bark';
  const trunk = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.18, 0.32, 1, 7), trunkMat, n);
  const leafMat = kind === 'pine'
    ? new THREE.MeshStandardMaterial({ color: '#2c4a36', roughness: 0.9, flatShading: true })
    : new THREE.MeshStandardMaterial({ color: '#e8a3b8', roughness: 0.8, flatShading: true, emissive: '#5a2030', emissiveIntensity: 0.25 });
  const clusters = kind === 'pine' ? 4 : 5;
  const leafGeo = kind === 'pine' ? new THREE.ConeGeometry(1, 1, 7) : new THREE.IcosahedronGeometry(1, 0);
  const leaves = new THREE.InstancedMesh(leafGeo, leafMat, n * clusters);
  trunk.castShadow = leaves.castShadow = true; trunk.receiveShadow = leaves.receiveShadow = true;
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3(), e = new THREE.Euler();
  positions.forEach(([x, y, z], i) => {
    const hgt = (kind === 'pine' ? 5 : 3.2) * (0.75 + rnd() * 0.5);
    q.setFromEuler(e.set((rnd() - 0.5) * 0.12, 0, (rnd() - 0.5) * 0.12));
    m.compose(p.set(x, y + hgt / 2, z), q, s.set(1, hgt, 1)); trunk.setMatrixAt(i, m);
    for (let c = 0; c < clusters; c++) {
      if (kind === 'pine') {
        const r = 1.9 - c * 0.38, yy = y + hgt * 0.55 + c * 1.0;
        m.compose(p.set(x, yy, z), q.identity(), s.set(r, 1.6, r));
      } else {
        const a = rnd() * Math.PI * 2, rr = c === 0 ? 0 : 0.9 + rnd() * 0.5;
        const r = 1.0 + rnd() * 0.6;
        m.compose(p.set(x + Math.cos(a) * rr, y + hgt + rnd() * 0.8, z + Math.sin(a) * rr), q.setFromEuler(e.set(rnd(), rnd(), rnd())), s.set(r, r * 0.8, r));
      }
      leaves.setMatrixAt(i * clusters + c, m);
    }
  });
  g.add(trunk, leaves);
  return g;
}

/** Mountain ridge ring at a given radius, coloured toward the fog with distance. */
export function mountainRing({ radius = 260, height = 90, color = '#4a4a5e', seed = 1, segments = 160, rows = 12, arc = Math.PI * 2, start = 0 } = {}) {
  const rnd = mulberry32(seed);
  const peaks = Array.from({ length: 24 }, () => ({ a: rnd() * Math.PI * 2, h: 0.4 + rnd() * 0.8, w: 0.08 + rnd() * 0.2 }));
  const geo = new THREE.BufferGeometry();
  const verts = [], cols = [], idx = [];
  const base = new THREE.Color(color), top = base.clone().lerp(new THREE.Color('#d8d4e0'), 0.25);
  for (let r = 0; r <= rows; r++) {
    for (let i = 0; i <= segments; i++) {
      const a = start + (i / segments) * arc;
      let hgt = 0;
      for (const p of peaks) {
        let d = Math.abs(a - p.a); d = Math.min(d, Math.PI * 2 - d);
        hgt = Math.max(hgt, p.h * Math.exp(-(d * d) / (p.w * p.w)));
      }
      hgt += 0.08 * Math.sin(a * 23 + seed) + 0.04 * Math.sin(a * 57) + 0.02 * Math.sin(a * 131 + seed);
      const v = r / rows;
      const y = Math.max(0, hgt) * height * Math.pow(v, 0.9);
      const rad = radius + (1 - v) * radius * 0.12;
      verts.push(Math.cos(a) * rad, y - 2, Math.sin(a) * rad);
      const c = base.clone().lerp(top, v * Math.max(0, hgt));
      cols.push(c.r, c.g, c.b);
    }
  }
  for (let r = 0; r < rows; r++) for (let i = 0; i < segments; i++) {
    const a = r * (segments + 1) + i, b = a + segments + 1;
    idx.push(a, b, a + 1, b, b + 1, a + 1);
  }
  geo.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
  geo.setAttribute('color', new THREE.Float32BufferAttribute(cols, 3));
  geo.setIndex(idx); geo.computeVertexNormals();
  const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, side: THREE.DoubleSide });
  return new THREE.Mesh(geo, mat);
}

/** Gradient sky dome with sun glow and optional stars. */
export function skyDome({ top = '#1a1838', horizon = '#e8955a', bottom = '#2a1c1c', sunDir = [0.6, 0.08, -0.8], sunColor = '#ffcf8a', stars = 0, radius = 900 } = {}) {
  const mat = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: {
      uTop: { value: new THREE.Color(top) }, uHorizon: { value: new THREE.Color(horizon) }, uBottom: { value: new THREE.Color(bottom) },
      uSunDir: { value: new THREE.Vector3(...sunDir).normalize() }, uSun: { value: new THREE.Color(sunColor) }, uStars: { value: stars }, uTime: { value: 0 },
    },
    vertexShader: /* glsl */`
      varying vec3 vDir;
      void main() { vDir = normalize(position); vec4 p = projectionMatrix * modelViewMatrix * vec4(position, 1.0); gl_Position = p.xyww; }`,
    fragmentShader: /* glsl */`
      uniform vec3 uTop, uHorizon, uBottom, uSun, uSunDir; uniform float uStars, uTime;
      varying vec3 vDir;
      float hash(vec3 p) { return fract(sin(dot(p, vec3(12.9898, 78.233, 45.164))) * 43758.5453); }
      void main() {
        vec3 d = normalize(vDir);
        float h = d.y;
        vec3 col = h > 0.0 ? mix(uHorizon, uTop, pow(smoothstep(0.0, 0.6, h), 0.7)) : mix(uHorizon, uBottom, smoothstep(0.0, -0.15, h));
        float s = max(dot(d, uSunDir), 0.0);
        col += uSun * (pow(s, 600.0) * 4.0 + pow(s, 24.0) * 0.5 + pow(s, 4.0) * 0.18);
        if (uStars > 0.0 && h > 0.05) {
          vec3 cell = floor(d * 220.0);
          float r = hash(cell);
          float tw = 0.6 + 0.4 * sin(uTime * 2.0 + r * 50.0);
          col += vec3(step(0.9965, r) * tw * uStars * smoothstep(0.05, 0.4, h));
        }
        gl_FragColor = vec4(col, 1.0);
        #include <colorspace_fragment>
      }`,
  });
  const m = new THREE.Mesh(new THREE.SphereGeometry(radius, 32, 16), mat);
  m.frustumCulled = false;
  m.renderOrder = -10;
  m.userData.update = (t) => { mat.uniforms.uTime.value = t; };
  return m;
}

/** Bronze incense burner (ding) with smoke. */
export function incenseBurner(M) {
  const g = new THREE.Group();
  const pts = [];
  for (let i = 0; i <= 12; i++) { const t = i / 12; pts.push(new THREE.Vector2(0.4 + Math.sin(t * Math.PI) * 0.55 + t * 0.15, t * 1.1)); }
  const bowl = mesh(new THREE.LatheGeometry(pts, 24), M.brass);
  bowl.position.y = 0.9; g.add(bowl);
  for (let i = 0; i < 3; i++) {
    const a = (i / 3) * Math.PI * 2;
    const leg = mesh(new THREE.CylinderGeometry(0.08, 0.12, 0.95, 8), M.brass);
    leg.position.set(Math.cos(a) * 0.55, 0.47, Math.sin(a) * 0.55); g.add(leg);
  }
  for (const s of [-1, 1]) {
    const handle = mesh(new THREE.TorusGeometry(0.22, 0.05, 8, 16, Math.PI), M.brass);
    handle.position.set(s * 0.65, 2.0, 0); handle.rotation.y = Math.PI / 2; g.add(handle);
  }
  const coal = mesh(new THREE.CircleGeometry(0.62, 20), new THREE.MeshBasicMaterial({ color: '#ff7a2a' }), { cast: false });
  coal.rotation.x = -Math.PI / 2; coal.position.y = 1.85; g.add(coal);
  return g;
}

/** Ground plane with vertex-coloured terrain blending into fog. */
export function terrain({ size = 600, seg = 120, color = '#4a4232', far = '#3a3a40', seed = 5, flat = 30 } = {}) {
  const geo = new THREE.PlaneGeometry(size, size, seg, seg);
  geo.rotateX(-Math.PI / 2);
  const rnd = mulberry32(seed);
  const pos = geo.attributes.position;
  const cols = [];
  const c1 = new THREE.Color(color), c2 = new THREE.Color(far), c3 = new THREE.Color('#5a5a3a');
  const ph = [rnd() * 10, rnd() * 10];
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), z = pos.getZ(i);
    const d = Math.hypot(x, z);
    const k = Math.max(0, (d - flat) / (size / 2 - flat));
    const y = k * (Math.sin(x * 0.03 + ph[0]) * 4 + Math.cos(z * 0.025 + ph[1]) * 5 + Math.sin((x + z) * 0.07) * 1.5) * Math.min(1, k * 3);
    pos.setY(i, y - 0.02);
    const c = c1.clone().lerp(c3, 0.5 + 0.5 * Math.sin(x * 0.1) * Math.cos(z * 0.12)).lerp(c2, Math.min(1, k * 1.2));
    cols.push(c.r, c.g, c.b);
  }
  geo.setAttribute('color', new THREE.Float32BufferAttribute(cols, 3));
  geo.computeVertexNormals();
  const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95 }));
  m.receiveShadow = true;
  return m;
}
