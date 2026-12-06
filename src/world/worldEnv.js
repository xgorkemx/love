// The open world (Phase 1 zone): walled caravan town "Dunhuang Gate", an oasis,
// desert dunes, eastern meadows, foothills, roads — with colliders, regions
// and data for the minimap.
import * as THREE from 'three';
import * as A from '../environments/architecture.js';
import * as P from './props.js';
import { Heightfield, WORLD, detailTexture, masks, fbm } from './terrain.js';
import { CollisionWorld } from './collision.js';
import { createSun } from '../lighting.js';
import { createParticleField } from '../particles.js';
import { mulberry32 } from '../utils.js';
import { stoneTiles } from '../textures.js';

export const REGIONS = {
  town: { name: 'Dunhuang Gate', music: 'world' },
  oasis: { name: 'Crescent Oasis', music: 'world' },
  desert: { name: 'Singing Dunes', music: 'world' },
  meadow: { name: 'Jade Meadows', music: 'world' },
  foothills: { name: 'Qilian Foothills', music: 'world' },
  road: { name: 'Caravan Road', music: 'world' },
};

export function regionAt(x, z) {
  if (Math.abs(x) < 64 && Math.abs(z) < 64) return 'town';
  const m = masks(x, z);
  if (m.oasisD < 48) return 'oasis';
  if (m.mountain > 0.45) return 'foothills';
  if (m.desert > 0.5) return 'desert';
  if (m.meadow > 0.5) return 'meadow';
  return 'road';
}

export function createWorldEnvironment(engine, onProgress = () => {}) {
  const scene = new THREE.Scene();
  const fogColor = new THREE.Color('#d6b48c');
  scene.fog = new THREE.FogExp2(fogColor, 0.0032);
  scene.background = fogColor;
  const rnd = mulberry32(2026);

  // ------------------------------------------------ sky & light
  const sunDir = new THREE.Vector3(-0.55, 0.62, 0.45).normalize();
  scene.add(A.skyDome({ top: '#3b6aa8', horizon: '#e6c9a0', bottom: '#b89470', sunDir: sunDir.toArray(), sunColor: '#fff0c8' }));
  {
    const envScene = new THREE.Scene();
    envScene.add(A.skyDome({ top: '#6a90c8', horizon: '#f0d8b0', bottom: '#a08060', sunDir: sunDir.toArray() }));
    scene.environment = engine.pmrem.fromScene(envScene, 0.04).texture;
    scene.environmentIntensity = 0.5;
  }
  const sun = createSun({ color: '#fff1d6', intensity: 3.0, position: sunDir.clone().multiplyScalar(80).toArray(), area: 42 });
  sun.shadow.camera.far = 260;
  scene.add(sun, sun.target);
  scene.add(new THREE.HemisphereLight('#bcd4ff', '#8a6a48', 1.1));
  onProgress('terrain');

  // ------------------------------------------------ terrain
  const hf = new Heightfield();
  const ground = hf.buildMesh(detailTexture());
  scene.add(ground);
  const H = (x, z) => hf.sample(x, z);
  const col = new CollisionWorld();
  const mapFeatures = { boxes: [], circles: [], roads: [], water: null, labels: [] };
  const M = A.createMaterials();
  const PM = P.propMaterials();
  const place = (obj, x, z, yaw = 0, yOff = 0) => { obj.position.set(x, H(x, z) + yOff, z); obj.rotation.y = yaw; scene.add(obj); return obj; };
  const box = (x, z, hx, hz, yaw = 0, kind = 'building') => { col.addBox(x, z, hx, hz, yaw, kind); mapFeatures.boxes.push({ x, z, hx, hz, yaw, kind }); };
  const circ = (x, z, r, kind = 'tree') => { col.addCircle(x, z, r, kind); if (kind !== 'tree') mapFeatures.circles.push({ x, z, r, kind }); };

  // ------------------------------------------------ water (oasis)
  const water = new THREE.Mesh(new THREE.CircleGeometry(WORLD.oasis.radius + 10, 48), PM.water);
  water.rotation.x = -Math.PI / 2; water.position.set(WORLD.oasis.x, hf.waterLevel, WORLD.oasis.z);
  water.receiveShadow = true;
  scene.add(water);
  mapFeatures.water = { x: WORLD.oasis.x, z: WORLD.oasis.z, level: hf.waterLevel };
  onProgress('town walls');

  // ------------------------------------------------ town walls, gates & towers
  const S = 64, gate = 7;
  const segLen = S - gate;
  for (const [cx, cz, yaw] of [[0, -S, 0], [0, S, 0], [-S, 0, Math.PI / 2], [S, 0, Math.PI / 2]]) {
    for (const side of [-1, 1]) {
      const off = side * (gate + segLen / 2);
      const x = cx + (yaw ? 0 : off), z = cz + (yaw ? off : 0);
      place(P.wallSegment(PM, segLen), x, z, yaw, -1.2);
      box(x, z, yaw ? 1.5 : segLen / 2, yaw ? segLen / 2 : 1.5, 0, 'wall');
    }
    // gate towers + decorative gateway
    for (const side of [-1, 1]) {
      const x = cx + (yaw ? 0 : side * (gate + 2.2)), z = cz + (yaw ? side * (gate + 2.2) : 0);
      place(P.watchTower(PM, M, { h: 10, s: 4.4 }), x, z, 0, -1);
      box(x, z, 2.2, 2.2, 0, 'wall');
    }
    const gw = A.gateway(M, { w: 11, h: 6.5 });
    gw.scale.setScalar(0.95);
    place(gw, cx, cz, yaw);
    for (const k of [-1, 1]) { // inner columns are solid
      const lx = k * (11 / 6) * 0.95;
      circ(cx + (yaw ? 0 : lx), cz + (yaw ? lx : 0), 0.45, 'post');
    }
  }
  for (const [x, z] of [[-S, -S], [S, -S], [-S, S], [S, S]]) { place(P.watchTower(PM, M, { h: 12, s: 6 }), x, z, 0, -1); box(x, z, 3, 3, 0, 'wall'); }
  mapFeatures.labels.push({ x: 0, z: -S - 10, text: 'North Gate' }, { x: 0, z: S + 10, text: 'South Gate' }, { x: -S - 14, z: 0, text: 'West Gate' }, { x: S + 13, z: 0, text: 'East Gate' });
  onProgress('temple district');

  // ------------------------------------------------ temple district
  const hall = A.templeHall(M, { w: 16, d: 10, colH: 4.4, roofH: 3.4, tiers: 2 });
  place(hall, 0, -42, 0, -0.1);
  box(0, -42, 9.6, 6.6, 0, 'temple');
  box(0, -42 + 6.5 + 1.3, 3.8, 1.4, 0, 'temple'); // stairs
  const pag = A.pagoda(M, { tiers: 6, base: 5 });
  place(pag, -44, -42); circ(-44, -42, 5.3, 'temple');
  const burner = A.incenseBurner(M); place(burner, 0, -18); circ(0, -18, 1.2, 'prop');
  scene.add(createParticleField({ count: 50, box: [2, 7, 2], center: [0, H(0, -18) + 2.2, -18], color: '#bcae9e', size: 0.9, speed: 0.35, wobble: 0.7, seed: 6, opacity: 0.08, additive: false, twinkle: 0 }));
  for (const s of [-1, 1]) {
    const b = A.bannerPole(M, { color: s < 0 ? '#8e1f16' : '#1f4e7a', glyph: s < 0 ? '商' : '路', height: 7.5, seed: s * 3, side: -s });
    place(b, s * 9, -30); circ(s * 9, -30, 0.25, 'post');
  }
  mapFeatures.labels.push({ x: 0, z: -42, text: 'Temple of the Jade Road' });

  // ------------------------------------------------ paved avenues (south gate → temple, west gate → east gate)
  const pave = (x0, x1, z0, z1, rot) => {
    const t = stoneTiles({ size: 512, tiles: 4, base: [158, 138, 110], seed: 21, offsetRows: true });
    const w = x1 - x0, d = z1 - z0;
    for (const tex of [t.map, t.bump]) if (tex) { tex.wrapS = tex.wrapT = THREE.RepeatWrapping; tex.repeat.set(w / 3, d / 3); tex.anisotropy = 8; }
    const mat = new THREE.MeshStandardMaterial({ map: t.map, bumpMap: t.bump, bumpScale: 1.5, roughness: 0.85, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 });
    const g = new THREE.PlaneGeometry(w, d, Math.ceil(w / 4), Math.ceil(d / 4)); g.rotateX(-Math.PI / 2);
    const pa = g.attributes.position;
    for (let i = 0; i < pa.count; i++) { const x = pa.getX(i) + (x0 + x1) / 2, z = pa.getZ(i) + (z0 + z1) / 2; pa.setY(i, H(x, z) + 0.05); }
    g.computeVertexNormals();
    const m = new THREE.Mesh(g, mat); m.position.set((x0 + x1) / 2, 0, (z0 + z1) / 2); m.receiveShadow = true; scene.add(m);
    mapFeatures.paved = mapFeatures.paved || []; mapFeatures.paved.push({ x0, x1, z0, z1 });
  };
  pave(-4.5, 4.5, -30, 66);
  pave(-66, -4.5, -3.5, 3.5); pave(4.5, 66, -3.5, 3.5);

  // ------------------------------------------------ main street: lanterns, market
  for (const z of [54, 42, 30, 18, 6]) for (const s of [-1, 1]) {
    const l = A.stoneLantern(M, { light: z === 30 || z === 6, seed: z + s }); place(l, s * 5.5, z); circ(s * 5.5, z, 0.5, 'post');
  }
  for (let i = 0; i < 5; i++) for (const s of [-1, 1]) {
    const z = 10 + i * 9.5, x = s * 12;
    const st = P.marketStall(PM, { seed: i * 7 + (s > 0 ? 3 : 0) });
    const yaw = s < 0 ? Math.PI / 2 : -Math.PI / 2;
    place(st, x, z, yaw);
    box(x, z, 1.6, 1.3, yaw, 'stall');
  }
  mapFeatures.labels.push({ x: 0, z: 30, text: 'Grand Bazaar' });
  const wellObj = P.well(PM, M); place(wellObj, 20, -8); circ(20, -8, 1.45, 'prop');
  onProgress('houses');

  // ------------------------------------------------ houses
  const houseSpots = [
    [-50, -18], [-36, -16], [-50, 2], [-36, 6], [-50, 24], [-34, 26], [-50, 46], [-34, 48], [-22, 50],
    [50, -44], [36, -46], [50, -24], [36, -22], [50, 24], [36, 26], [50, 46], [34, 48], [22, 50], [-24, -28], [24, -30],
  ];
  houseSpots.forEach(([x, z], i) => {
    const w = 6 + rnd() * 3, d = 5 + rnd() * 2.5, h = 3.6 + rnd() * 2;
    const yaw = x < 0 ? Math.PI / 2 : -Math.PI / 2; // doors face the main street
    place(P.adobeHouse(PM, M, { w, d, h, seed: i + 11, tiled: i % 3 === 0 }), x, z, yaw, -0.05);
    box(x, z, w / 2, d / 2, yaw, 'building');
  });
  // caravan station by the east gate
  for (let i = 0; i < 3; i++) {
    const c = P.camel(PM, { seed: i + 2 });
    const x = 46 + i * 0.5, z = -2 + i * 4.2;
    place(c, x, z, Math.PI + (rnd() - 0.5) * 0.4); circ(x - 0.2, z, 1.3, 'animal'); circ(x + 1.3, z, 0.8, 'animal');
  }
  for (const [x, z] of [[40, 10], [41, -8], [26, 4]]) { place(P.cargoPile(PM, { seed: x + z }), x, z, rnd() * 3); circ(x, z, 1.6, 'prop'); }
  mapFeatures.labels.push({ x: 44, z: 4, text: 'Caravanserai' });
  // town trees
  const townTrees = [[-20, -30], [20, -36], [-14, -6], [14, 4], [-26, 14], [28, 16], [-20, 36], [22, 38]];
  scene.add(withHeights(A.trees(townTrees.map(([x, z]) => [x, 0, z]), { kind: 'blossom', seed: 31 }), H, townTrees));
  townTrees.forEach(([x, z]) => circ(x, z, 0.4));
  onProgress('oasis');

  // ------------------------------------------------ oasis
  for (let i = 0; i < 16; i++) {
    const a = (i / 16) * Math.PI * 2 + rnd() * 0.3, r = WORLD.oasis.radius + 4 + rnd() * 10;
    const x = WORLD.oasis.x + Math.cos(a) * r, z = WORLD.oasis.z + Math.sin(a) * r;
    if (H(x, z) < hf.waterLevel + 0.2) continue;
    place(P.palm(PM, { seed: i + 40, height: 6 + rnd() * 4 }), x, z); circ(x, z, 0.35);
  }
  mapFeatures.labels.push({ x: WORLD.oasis.x, z: WORLD.oasis.z - 34, text: 'Crescent Oasis' });

  // ------------------------------------------------ roads (ribbons following the ground)
  const roads = [
    [[-66, 0], [-110, 6], [-160, 22], [-215, 30], [-255, 26]],
    [[66, 0], [86, -10], [100, -50], [140, -62], [190, -40], [240, -20]],
    [[0, 66], [6, 110], [-4, 160], [8, 210], [0, 255]],
    [[0, -66], [-10, -110], [6, -170], [0, -240]],
  ];
  const roadMat = new THREE.MeshStandardMaterial({ color: '#b39872', roughness: 1, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  for (const pts of roads) { scene.add(roadRibbon(pts, 4.6, H, roadMat)); mapFeatures.roads.push(pts); }
  onProgress('wilderness');

  // ------------------------------------------------ wilderness: pines, rocks, grass, ruins
  const pines = [], rocks = [], grass = [];
  for (let i = 0; i < 2600; i++) {
    const x = (rnd() - 0.5) * 560, z = (rnd() - 0.5) * 560;
    const m = masks(x, z);
    if (Math.abs(x) < 72 && Math.abs(z) < 72) continue;
    if (m.oasisD < WORLD.oasis.radius + 6) continue;
    if (nearRoad(x, z, roads, 4)) continue;
    const y = H(x, z);
    if (m.meadow > 0.6 && m.mountain < 0.3 && rnd() < 0.18 && pines.length < 260) pines.push([x, y, z]);
    else if ((m.desert > 0.5 || m.mountain > 0.3) && rnd() < 0.08) rocks.push([x, y, z, 0.6 + rnd() * (m.mountain > 0.3 ? 3 : 1.4)]);
    else if (rnd() < 0.03) rocks.push([x, y, z, 0.4 + rnd() * 0.8]);
  }
  for (let i = 0; i < 14000; i++) {
    const x = (rnd() - 0.5) * 520, z = (rnd() - 0.5) * 520;
    const m = masks(x, z);
    const lush = m.meadow * (1 - m.mountain) + m.oasis * 0.8;
    if (lush < 0.35 || rnd() > lush) continue;
    if (Math.abs(x) < 66 && Math.abs(z) < 66) continue;
    const y = H(x, z);
    if (y < hf.waterLevel + 0.1) continue;
    grass.push([x, y, z]);
  }
  scene.add(A.trees(pines, { kind: 'pine', seed: 12 }));
  pines.forEach(([x, , z]) => circ(x, z, 0.45));
  scene.add(P.rockField(PM, rocks));
  rocks.forEach(([x, , z, s]) => { if (s > 0.9) circ(x, z, s * 0.8, 'rock'); });
  if (grass.length) scene.add(P.grassField(grass));
  // ruined beacon in the dunes
  const ruin = P.watchTower(PM, M, { h: 8, s: 5 }); place(ruin, -150, 46, 0.3, -1.5); box(-150, 46, 2.6, 2.6, 0.3, 'ruin');
  for (let i = 0; i < 6; i++) { const x = -150 + Math.cos(i) * 9, z = 46 + Math.sin(i * 1.7) * 9; const s = P.wallSegment(PM, 4 + rnd() * 4, { h: 2 + rnd() * 2, thick: 1.5 }); place(s, x, z, rnd() * 3, -0.8); }
  mapFeatures.labels.push({ x: -150, z: 58, text: 'Old Beacon' }, { x: -190, z: -40, text: 'Singing Dunes' }, { x: 180, z: 60, text: 'Jade Meadows' });
  onProgress('atmosphere');

  // ------------------------------------------------ atmosphere that follows the player
  const ambient = new THREE.Group();
  const motes = createParticleField({ count: 260, box: [60, 16, 60], center: [0, 0, 0], color: '#fff1d0', size: 0.06, speed: 0.12, wobble: 1.2, seed: 91, opacity: 0.5 });
  ambient.add(motes);
  scene.add(ambient);

  const focus = new THREE.Vector3();
  return {
    name: 'world',
    scene, heightfield: hf, collision: col, mapFeatures, roads,
    ground, waterLevel: hf.waterLevel,
    sun, sunDir,
    /** Keep shadows and ambient particles centred on the player. */
    setFocus(p) {
      focus.copy(p);
      // snap the shadow frustum to texel increments to avoid shimmering
      const texel = (42 * 2) / (sun.shadow.mapSize.x || 2048);
      const fx = Math.round(p.x / texel) * texel, fz = Math.round(p.z / texel) * texel;
      sun.target.position.set(fx, p.y, fz);
      sun.position.set(fx, p.y, fz).addScaledVector(sunDir, 90);
      ambient.position.set(p.x, p.y - 2, p.z);
    },
  };
}

function withHeights(group, H, pts) {
  // A.trees takes y from the points; positions were passed with y=0 → lift instance matrices
  const m = new THREE.Matrix4(), p = new THREE.Vector3(), q = new THREE.Quaternion(), s = new THREE.Vector3();
  group.children.forEach((inst) => {
    const per = inst.count / pts.length;
    for (let i = 0; i < inst.count; i++) {
      inst.getMatrixAt(i, m); m.decompose(p, q, s);
      const [x, z] = pts[Math.floor(i / per)];
      p.y += H(x, z); m.compose(p, q, s); inst.setMatrixAt(i, m);
    }
    inst.instanceMatrix.needsUpdate = true;
  });
  return group;
}

function nearRoad(x, z, roads, w) {
  for (const pts of roads) for (let i = 0; i < pts.length - 1; i++) {
    if (distSeg(x, z, pts[i], pts[i + 1]) < w) return true;
  }
  return false;
}
export function distSeg(x, z, a, b) {
  const dx = b[0] - a[0], dz = b[1] - a[1];
  const t = Math.max(0, Math.min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz)));
  return Math.hypot(x - (a[0] + dx * t), z - (a[1] + dz * t));
}

/** Smooth ribbon mesh along a polyline, draped on the terrain. */
function roadRibbon(pts, width, H, mat) {
  const curve = new THREE.CatmullRomCurve3(pts.map(([x, z]) => new THREE.Vector3(x, 0, z)));
  const len = curve.getLength(), n = Math.ceil(len / 1.2);
  const verts = [], uvs = [], idx = [];
  const p = new THREE.Vector3(), tan = new THREE.Vector3();
  for (let i = 0; i <= n; i++) {
    const t = i / n;
    curve.getPointAt(t, p); curve.getTangentAt(t, tan);
    const nx = -tan.z, nz = tan.x;
    const jitter = fbm(p.x / 20, p.z / 20, 2) * 0.8;
    for (const s of [-1, 1]) {
      const x = p.x + nx * s * (width / 2 + jitter), z = p.z + nz * s * (width / 2 + jitter);
      verts.push(x, Math.max(H(x, z), H((x + p.x) / 2, (z + p.z) / 2)) + 0.12, z); uvs.push(s < 0 ? 0 : 1, t * len / 4);
    }
    if (i < n) { const a = i * 2; idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  g.setIndex(idx); g.computeVertexNormals();
  const m = new THREE.Mesh(g, mat); m.receiveShadow = true;
  return m;
}
