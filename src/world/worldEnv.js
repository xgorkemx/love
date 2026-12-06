// The continent: two capitals (Dunhuang Gate with its Phase 1 walled core plus
// outer districts, and Aurelion), the Caravan Road between them with bridges,
// rivers, lakes, a waterfall, settlements, ruins, hunting zones, vegetation and
// wildlife — with colliders, regions and data for the minimap / world map.
import * as THREE from 'three';
import * as A from '../environments/architecture.js';
import * as P from './props.js';
import * as Q2 from './props2.js';
import { Heightfield, WORLD, detailTexture, dominantStyle } from './terrain.js';
import { CollisionWorld } from './collision.js';
import { createSun } from '../lighting.js';
import { createParticleField } from '../particles.js';
import { mulberry32 } from '../utils.js';
import { stoneTiles } from '../textures.js';
import { batchStatic } from './batch.js';
import { buildVegetation, vegetationPBR } from './vegetation.js';
import { buildWater } from './water.js';
import { createOcean } from './ocean.js';
import { buildDunhuangOuter, buildAurelion } from './cities.js';
import { buildWilds } from './wilds.js';
import { createSky } from './sky.js';
import { createWildlife } from './wildlife.js';
import { CITIES, ZONES, ROADS, SETTLEMENTS, zoneAt, cityAt } from '../logic/zones.js';
import { splatTerrain, applySurfaces, hdriEnvironment } from './pbr.js';

/** Region key at a point: a city id, a zone id, a settlement id, or 'wilds'. */
export function regionAt(x, z) {
  const c = cityAt(x, z, 4);
  if (c) return c;
  for (const s of SETTLEMENTS) if (Math.hypot(x - s.x, z - s.z) < 30) return s.id;
  const zn = zoneAt(x, z);
  if (zn) return zn.id;
  return 'wilds';
}
export const REGIONS = new Proxy({}, {
  get(_, k) {
    if (CITIES[k]) return { name: CITIES[k].name, kind: 'city', music: 'world' };
    const zn = ZONES.find((z) => z.id === k); if (zn) return { name: zn.name, kind: 'zone', zone: zn, music: 'world' };
    const s = SETTLEMENTS.find((x) => x.id === k); if (s) return { name: s.name, kind: 'settlement', music: 'world' };
    return { name: 'Silk Road Steppe', kind: 'wilds', music: 'world' };
  },
});

export function createWorldEnvironment(engine, onProgress = () => {}, pbr = null, lib = null) {
  const scene = new THREE.Scene();
  const fogColor = new THREE.Color('#d6b48c');
  scene.fog = new THREE.FogExp2(fogColor, 0.0028);
  scene.background = fogColor;
  const rnd = mulberry32(2026);

  // ------------------------------------------------ sky & light
  const sunDir = new THREE.Vector3(-0.55, 0.62, 0.45).normalize();
  const dome = A.skyDome({ top: '#3b6aa8', horizon: '#e6c9a0', bottom: '#b89470', sunDir: sunDir.toArray(), sunColor: '#fff0c8', radius: 1500 });
  scene.add(dome);
  {
    const envScene = new THREE.Scene();
    envScene.add(A.skyDome({ top: '#6a90c8', horizon: '#f0d8b0', bottom: '#a08060', sunDir: sunDir.toArray() }));
    scene.environment = pbr ? hdriEnvironment(engine, pbr.hdr) : engine.pmrem.fromScene(envScene, 0.04).texture;
    scene.environmentIntensity = 0.5;
  }
  const sun = createSun({ color: '#fff1d6', intensity: 3.0, position: sunDir.clone().multiplyScalar(80).toArray(), area: 42 });
  sun.shadow.camera.far = 260;
  scene.add(sun, sun.target);
  const hemi = new THREE.HemisphereLight('#bcd4ff', '#8a6a48', 1.1);
  scene.add(hemi);
  onProgress('terrain');

  // ------------------------------------------------ terrain
  const hf = new Heightfield();
  const ground = hf.buildMesh(detailTexture());
  if (pbr) splatTerrain(ground.userData.material, pbr.terrain);
  scene.add(ground);
  const H = (x, z) => hf.ground(x, z);
  const col = new CollisionWorld();
  const mapFeatures = { boxes: [], circles: [], roads: [], water: null, labels: [], paved: [], settlements: [], bridges: [], portals: [], rivers: [], lakes: [] };
  const M = A.createMaterials();
  const PM = P.propMaterials();
  const statics = new THREE.Group(); statics.name = 'statics';
  scene.add(statics);
  const place = (obj, x, z, yaw = 0, yOff = 0) => { obj.position.set(x, H(x, z) + yOff, z); obj.rotation.y = yaw; statics.add(obj); return obj; };
  const placeLoose = (obj, x, z, yaw = 0, yOff = 0) => { obj.position.set(x, H(x, z) + yOff, z); obj.rotation.y = yaw; obj.userData.noBatch = true; scene.add(obj); return obj; };
  const box = (x, z, hx, hz, yaw = 0, kind = 'building') => { col.addBox(x, z, hx, hz, yaw, kind); mapFeatures.boxes.push({ x, z, hx, hz, yaw, kind }); };
  const circ = (x, z, r, kind = 'tree') => { col.addCircle(x, z, r, kind); if (kind !== 'tree') mapFeatures.circles.push({ x, z, r, kind }); };
  const paveMats = {};
  const paveMat = (kind) => paveMats[kind] ||= (() => {
    const base = kind === 'cobble' ? [150, 146, 136] : kind === 'garden' ? [170, 160, 140] : [158, 138, 110];
    const t = stoneTiles({ size: 512, tiles: 4, base, seed: kind === 'cobble' ? 33 : 21, offsetRows: true });
    for (const tex of [t.map, t.bump]) if (tex) { tex.wrapS = tex.wrapT = THREE.RepeatWrapping; tex.anisotropy = 8; }
    return new THREE.MeshStandardMaterial({ map: t.map, bumpMap: t.bump, bumpScale: 1.5, roughness: 0.85, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 });
  })();
  const pave = (x0, x1, z0, z1, kind = 'stone') => {
    const w = x1 - x0, d = z1 - z0;
    const g = new THREE.PlaneGeometry(w, d, Math.ceil(w / 4), Math.ceil(d / 4)); g.rotateX(-Math.PI / 2);
    const pa = g.attributes.position, uv = g.attributes.uv;
    for (let i = 0; i < pa.count; i++) { const x = pa.getX(i) + (x0 + x1) / 2, z = pa.getZ(i) + (z0 + z1) / 2; pa.setY(i, H(x, z) + 0.05); uv.setXY(i, x / 3, z / 3); }
    g.computeVertexNormals();
    const m = new THREE.Mesh(g, paveMat(kind)); m.position.set((x0 + x1) / 2, 0, (z0 + z1) / 2); m.receiveShadow = true; statics.add(m);
    mapFeatures.paved.push({ x0, x1, z0, z1 });
  };
  const reserved = [];
  const reserve = (x0, x1, z0, z1) => reserved.push([x0, x1, z0, z1]);
  const isReserved = (x, z, pad = 0) => reserved.some(([a, b, c, d]) => x > a - pad && x < b + pad && z > c - pad && z < d + pad);
  const label = (x, z, text) => mapFeatures.labels.push({ x, z, text });
  const interactables = [], guards = [], portals = [];
  const decks = (d) => hf.addDeck(d);
  /**
   * Place a library model (public/assets/environment) and register its colliders.
   * Returns false when the model is not available so callers can fall back to
   * the procedural builders.
   */
  const model = (id, x, z, yaw = 0, { scale = 1, yOff = 0, collide = true, kind = 'building', sink = 0.15 } = {}) => {
    if (!lib || !lib.has(id)) return false;
    const [hx, hz] = lib.half(id, scale), c = Math.cos(yaw), s = Math.sin(yaw);
    let y = H(x, z);
    for (const [ax, az] of [[-hx, -hz], [hx, -hz], [hx, hz], [-hx, hz]]) y = Math.min(y, H(x + ax * c + az * s, z - ax * s + az * c));
    const cols = lib.add(id, x, y - sink + yOff, z, yaw, scale);
    if (collide) for (const [bx, bz, bhx, bhz, byaw] of cols) box(bx, bz, bhx, bhz, byaw, kind);
    return true;
  };
  const ctx = {
    model, lib,
    scene, statics, hf, H, place, placeLoose, box, circ, M, PM, rnd, mapFeatures, pave, reserve, label, guards, interactables, deck: decks,
    bounds: WORLD,
    trees: (pts, kind) => { statics.add(withHeights(A.trees(pts.map(([x, z]) => [x, 0, z]), { kind, seed: pts.length * 7 }), H, pts)); pts.forEach(([x, z]) => circ(x, z, 0.4)); },
    portal: (id, x, z, yaw, style) => { const p = Q2.portal({ style }); placeLoose(p, x, z, yaw, 0); circ(x - 5.6, z, 1.1, 'post'); circ(x + 5.6, z, 1.1, 'post'); circ(x, z, 2.4, 'portal'); portals.push({ id, x, z, obj: p }); mapFeatures.portals.push({ x, z, id }); label(x, z + 10, 'Portal'); },
    fillHouses: (x0, x1, z0, z1, skip, style) => {
      const r = mulberry32(Math.round(x0 * 13 + z0));
      for (let z = z0; z < z1; z += 15) for (let x = x0; x < x1; x += 15) {
        const hx = x + (r() - 0.5) * 4, hz = z + (r() - 0.5) * 4;
        if (skip(hx, hz) || isReserved(hx, hz, 7) || r() < 0.2) continue;
        let w = 6 + r() * 3, d = 5 + r() * 2.5;
        const yaw = Math.round(r() * 4) * Math.PI / 2;
        // mix the library's distinct house designs with the procedural ones
        const pool = HOUSE_POOLS[style] || [];
        const pick = pool[Math.floor(r() * pool.length)];
        if (pick && lib?.has(pick)) {
          const sz = lib.info(pick).size, sc = Math.min(1, 11 / Math.max(sz[0], sz[2]));
          model(pick, hx, hz, yaw, { scale: sc });
          [w, d] = [sz[0] * sc, sz[2] * sc];
        } else {
          if (style === 'gabled') place(Q2.gabledHouse({ w, d, h: 3.4 + r() * 1.2, floors: r() < 0.6 ? 2 : 1, roof: r() < 0.5 ? 'slate' : 'terracotta', seed: Math.round(hx * 7 + hz) }), hx, hz, yaw, -0.05);
          else place(P.adobeHouse(PM, M, { w, d, h: 3.6 + r() * 2, seed: Math.round(hx * 7 + hz), tiled: r() < 0.35 }), hx, hz, yaw, -0.05);
          box(hx, hz, w / 2, d / 2, yaw, 'building');
        }
        if (r() < 0.25) { const tx = hx + (r() < 0.5 ? -1 : 1) * (w / 2 + 2.5), tz = hz; if (!isReserved(tx, tz, 2)) ctx.trees([[tx, tz]], style === 'gabled' ? 'pine' : 'blossom'); }
      }
    },
  };

  // ------------------------------------------------ Dunhuang oasis water (moved into the north-east garden district)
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
  statics.parent.add(createParticleField({ count: 50, box: [2, 7, 2], center: [0, H(0, -18) + 2.2, -18], color: '#bcae9e', size: 0.9, speed: 0.35, wobble: 0.7, seed: 6, opacity: 0.08, additive: false, twinkle: 0 }));
  for (const s of [-1, 1]) {
    const b = A.bannerPole(M, { color: s < 0 ? '#8e1f16' : '#1f4e7a', glyph: s < 0 ? '商' : '路', height: 7.5, seed: s * 3, side: -s });
    place(b, s * 9, -30); circ(s * 9, -30, 0.25, 'post');
  }
  mapFeatures.labels.push({ x: 0, z: -42, text: 'Temple of the Jade Road' });

  // ------------------------------------------------ paved avenues (south gate → temple, west gate → east gate)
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
  statics.add(withHeights(A.trees(townTrees.map(([x, z]) => [x, 0, z]), { kind: 'blossom', seed: 31 }), H, townTrees));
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

  onProgress('districts');
  buildDunhuangOuter(ctx);
  onProgress('aurelion');
  buildAurelion(ctx);

  // ------------------------------------------------ roads + bridges (wherever a road crosses water)
  onProgress('roads');
  const roadMat = new THREE.MeshStandardMaterial({ color: '#b39872', roughness: 1, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  const roads = ROADS.map((r) => r.pts);
  for (const r of ROADS) { scene.add(roadRibbon(r.pts, r.main ? 6 : 4.2, hf, roadMat)); mapFeatures.roads.push(r.pts); }
  for (const r of ROADS) for (const b of findCrossings(r.pts, hf)) {
    const len = b.len + 8, kind = b.wide ? 'stone' : 'wood', width = r.main ? 6 : 4.5;
    const y0 = hf.ground(b.x - b.dx * len / 2, b.z - b.dz * len / 2) + 0.05, y1 = hf.ground(b.x + b.dx * len / 2, b.z + b.dz * len / 2) + 0.05;
    const yaw = Math.atan2(b.dx, b.dz);
    const arch = Math.max(0.6, b.water - Math.min(y0, y1) + (kind === 'stone' ? 1.6 : 1.0));
    const br = Q2.bridge({ length: len, width, kind, arch, y0, y1 });
    br.position.set(b.x, 0, b.z); br.rotation.y = yaw; statics.add(br);
    hf.addDeck({ x: b.x, z: b.z, hx: width / 2, hz: len / 2, yaw, y0, y1, arch });
    for (const s of [-1, 1]) col.addBox(b.x + Math.cos(yaw) * s * (width / 2 + 0.3), b.z - Math.sin(yaw) * s * (width / 2 + 0.3), 0.25, len / 2 - 3.5, yaw, 'rail');
    mapFeatures.bridges.push({ x: b.x, z: b.z, yaw, len, width, kind });
  }
  onProgress('water');
  const waterGroup = buildWater(hf, scene);
  ctx.waterfall = waterGroup.userData.waterfall;
  ctx.waterfalls = waterGroup.userData.waterfalls;
  const ocean = createOcean(hf, scene, engine.camera);
  onProgress('settlements');
  const inCity = (x, z, pad = 0) => !!cityAt(x, z, pad);
  ctx.inCity = inCity;
  ctx.blocked = (x, z, pad = 0) => inCity(x, z, 10 + pad) || nearRoad(x, z, roads, 4 + pad) || SETTLEMENTS.some((s) => Math.hypot(x - s.x, z - s.z) < 26 + pad) || nearPortal(x, z);
  buildWilds(ctx);

  // ------------------------------------------------ vegetation
  onProgress('forests');
  const blockedVeg = (x, z) => inCity(x, z, 8) || nearRoad(x, z, roads, 3.5) || SETTLEMENTS.some((s) => Math.hypot(x - s.x, z - s.z) < 24) || mapFeatures.bridges.some((b) => Math.hypot(x - b.x, z - b.z) < b.len / 2 + 4);
  const veg = buildVegetation(hf, col, blockedVeg, P.grassField);
  if (pbr) vegetationPBR(pbr.sets.bark, pbr.sets.grass);
  scene.add(veg.group);
  const wildlife = createWildlife(scene, hf, blockedVeg);

  // ------------------------------------------------ batch static geometry
  onProgress('batching');
  if (pbr) {
    const extra = [];
    const seen = new Set();
    statics.traverse((o) => { const m = o.material; if (m && !Array.isArray(m) && m.name === 'bark' && !seen.has(m)) { seen.add(m); extra.push([m, 'bark', { color: '#c8b8a8', tile: 1.2 }]); } });
    applySurfaces(pbr.sets, { M, PM, Q: Q2.materials2(), pave: paveMats, extra });
  }
  scene.add(batchStatic(statics));
  if (lib) { lib.build(); scene.add(lib.group); }

  // ------------------------------------------------ atmosphere that follows the player
  const ambient = new THREE.Group();
  const motes = createParticleField({ count: 260, box: [60, 16, 60], center: [0, 0, 0], color: '#fff1d0', size: 0.06, speed: 0.12, wobble: 1.2, seed: 91, opacity: 0.5 });
  ambient.add(motes);
  scene.add(ambient);
  const sky = createSky({ scene, sun, sunDir, hemi, dome, fogColor, terrainMat: ground.userData.material, ambient, ibl: !!pbr });

  const focus = new THREE.Vector3();
  let lodT = 0, lastFocus = null;
  return {
    name: 'world',
    scene, heightfield: hf, collision: col, mapFeatures, roads,
    ground, waterLevel: hf.waterLevel,
    sun, sunDir, sky, interactables, guards, portals, wildlife, models: lib, ocean,
    surfaceAt(x, z) { const c = cityAt(x, z); if (c) return 'stone'; if (z > 900 && hf.ground(x, z) < 3) return 'sand'; const st = dominantStyle(x, z); return st === 'desert' || st === 'canyon' || st === 'ravine' || st === 'citadel' || st === 'ruins' || st === 'island' ? 'sand' : st === 'snow' ? 'snow' : 'grass'; },
    /** Keep shadows, LOD, vegetation and ambient particles centred on the player. */
    setFocus(p, dt = 0, t = 0) {
      focus.copy(p);
      const texel = (42 * 2) / (sun.shadow.mapSize.x || 2048);
      const fx = Math.round(p.x / texel) * texel, fz = Math.round(p.z / texel) * texel;
      sun.target.position.set(fx, p.y, fz);
      sun.position.set(fx, p.y, fz).addScaledVector(sky.lightDir, 90);
      ambient.position.set(p.x, p.y - 2, p.z);
      dome.position.set(p.x, 0, p.z);
      const jump = !lastFocus || Math.hypot(p.x - lastFocus.x, p.z - lastFocus.z) > 60;
      if (jump || (lodT -= dt) <= 0) { lodT = 0.25; ground.userData.updateLod(p, 520, jump ? 64 : 2); }
      (lastFocus ||= new THREE.Vector3()).copy(p);
      veg.update(p, t);
      if (lib) lib.update(p, dt);
      wildlife.update(dt, p, t);
      sky.update(dt, p, t);
      ocean.update(t);
      ocean.applyFog(scene.fog);
    },
    /** Distance to the nearest waterfall (for the ambient roar). */
    fallsNear(p) { let d = Infinity; for (const f of waterGroup.userData.waterfalls) d = Math.min(d, Math.hypot(p.x - f.x, p.z - f.z)); return d; },
  };
}

const HOUSE_POOLS = {
  gabled: ['timber_house', 'stone_cottage', 'townhouse', 'watchtower_house', 'kk_home_a', 'kk_home_b', 'kk_home_a_red', 'timber_house', 'townhouse', null],
  adobe: ['adobe_house', 'eastern_house', 'adobe_house', null, null],
};

function nearPortal(x, z) { return Object.values(CITIES).some((c) => Math.hypot(x - c.portal.x, z - c.portal.z) < 12); }

function withHeights(group, H, pts) {
  const m = new THREE.Matrix4(), p = new THREE.Vector3(), q = new THREE.Quaternion(), s = new THREE.Vector3();
  group.children.forEach((inst) => {
    const per = inst.count / pts.length;
    for (let i = 0; i < inst.count; i++) {
      inst.getMatrixAt(i, m); m.decompose(p, q, s);
      const [x, z] = pts[Math.floor(i / per)];
      p.y += H(x, z); m.compose(p, q, s); inst.setMatrixAt(i, m);
    }
    inst.instanceMatrix.needsUpdate = true;
    inst.computeBoundingSphere();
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

/** Spans where a road polyline runs over water: [{ x, z, dx, dz, len, water, wide }] */
function findCrossings(pts, hf) {
  const out = [];
  const curve = new THREE.CatmullRomCurve3(pts.map(([x, z]) => new THREE.Vector3(x, 0, z)));
  const len = curve.getLength(), n = Math.ceil(len / 1.5), p = new THREE.Vector3();
  let start = null, wmax = -Infinity;
  for (let i = 0; i <= n; i++) {
    curve.getPointAt(i / n, p);
    const wet = hf.waterAt(p.x, p.z) > hf.ground(p.x, p.z) - 0.2;
    if (wet && !start) { start = p.clone(); wmax = hf.waterAt(p.x, p.z); }
    if (wet) wmax = Math.max(wmax, hf.waterAt(p.x, p.z));
    if (!wet && start) {
      const end = p.clone(), d = end.clone().sub(start), L = d.length();
      if (L > 1) out.push({ x: (start.x + end.x) / 2, z: (start.z + end.z) / 2, dx: d.x / L, dz: d.z / L, len: L, water: wmax, wide: L > 12 });
      start = null;
    }
  }
  return out;
}

/** Smooth ribbon mesh along a polyline, draped on the ground (sinks under water where bridges carry the road). */
function roadRibbon(pts, width, hf, mat) {
  const curve = new THREE.CatmullRomCurve3(pts.map(([x, z]) => new THREE.Vector3(x, 0, z)));
  const len = curve.getLength(), n = Math.ceil(len / 1.5);
  const verts = [], uvs = [], idx = [];
  const p = new THREE.Vector3(), tan = new THREE.Vector3();
  for (let i = 0; i <= n; i++) {
    const t = i / n;
    curve.getPointAt(t, p); curve.getTangentAt(t, tan);
    const nx = -tan.z, nz = tan.x;
    for (const s of [-1, 1]) {
      const x = p.x + nx * s * width / 2, z = p.z + nz * s * width / 2;
      verts.push(x, Math.max(hf.ground(x, z), hf.ground((x + p.x) / 2, (z + p.z) / 2)) + 0.12, z); uvs.push(s < 0 ? 0 : 1, t * len / 4);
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
