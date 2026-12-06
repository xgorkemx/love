// The two capitals. Dunhuang Gate keeps its Phase 1 walled core and gains an
// outer ring of districts; Aurelion is a new western citadel at the end of the
// Caravan Road. Builders only place geometry and register colliders / map data.
import * as THREE from 'three';
import * as A from '../environments/architecture.js';
import * as P from './props.js';
import * as Q2 from './props2.js';
import { CITIES } from '../logic/zones.js';
import { WORLD } from './terrain.js';

// ------------------------------------------------------------------ Dunhuang Gate: outer districts
export function buildDunhuangOuter(ctx) {
  const { place, box, circ, M, PM, rnd } = ctx;
  const Q = Q2.materials2();
  const S = CITIES.dunhuang.half, gate = 9, inner = 64;
  const mdl = ctx.model;

  // outer walls with gate towers, mid towers and corner bastions
  const segLen = S - gate;
  for (const [cx, cz, yaw] of [[0, -S, 0], [0, S, 0], [-S, 0, Math.PI / 2], [S, 0, Math.PI / 2]]) {
    for (const side of [-1, 1]) {
      const off = side * (gate + segLen / 2), x = cx + (yaw ? 0 : off), z = cz + (yaw ? off : 0);
      place(P.wallSegment(PM, segLen, { h: 9, thick: 3.4 }), x, z, yaw, -1.2);
      box(x, z, yaw ? 1.7 : segLen / 2, yaw ? segLen / 2 : 1.7, 0, 'wall');
      const mx = cx + (yaw ? 0 : side * (gate + segLen * 0.55)), mz = cz + (yaw ? side * (gate + segLen * 0.55) : 0);
      place(P.watchTower(PM, M, { h: 12, s: 5 }), mx, mz, 0, -1); box(mx, mz, 2.5, 2.5, 0, 'wall');
    }
    for (const side of [-1, 1]) {
      const x = cx + (yaw ? 0 : side * (gate + 2.6)), z = cz + (yaw ? side * (gate + 2.6) : 0);
      place(P.watchTower(PM, M, { h: 14, s: 5.2 }), x, z, 0, -1); box(x, z, 2.6, 2.6, 0, 'wall');
    }
    const gw = A.gateway(M, { w: 14, h: 8.5 }); place(gw, cx, cz, yaw);
    for (const k of [-1, 1]) { const lx = k * (14 / 6); circ(cx + (yaw ? 0 : lx), cz + (yaw ? lx : 0), 0.5, 'post'); }
    ctx.guards.push({ x: cx + (yaw ? (cx > 0 ? -4 : 4) : -5), z: cz + (yaw ? -5 : (cz > 0 ? -4 : 4)), yaw: Math.atan2(-cx, -cz) + Math.PI });
    ctx.guards.push({ x: cx + (yaw ? (cx > 0 ? -4 : 4) : 5), z: cz + (yaw ? 5 : (cz > 0 ? -4 : 4)), yaw: Math.atan2(-cx, -cz) + Math.PI });
  }
  for (const [x, z] of [[-S, -S], [S, -S], [-S, S], [S, S]]) { place(P.watchTower(PM, M, { h: 15, s: 8 }), x, z, 0, -1); box(x, z, 4, 4, 0, 'wall'); }
  ctx.label(0, -S - 12, 'Great North Gate'); ctx.label(0, S + 12, 'Great South Gate'); ctx.label(-S - 16, 0, 'Great West Gate'); ctx.label(S + 16, 0, 'Great East Gate');

  // avenues from the inner gates to the outer gates
  ctx.pave(-4.5, 4.5, -S, -inner); ctx.pave(-4.5, 4.5, 66, S);
  ctx.pave(-S, -inner, -3.5, 3.5); ctx.pave(inner, S, -3.5, 3.5);
  ctx.reserve(-12, 12, -S, -inner); ctx.reserve(-12, 12, inner, S); ctx.reserve(-S, -inner, -12, 12); ctx.reserve(inner, S, -12, 12);
  for (let d = 76; d < S - 6; d += 14) for (const s of [-1, 1]) {
    for (const [x, z] of [[s * 6.5, d], [s * 6.5, -d], [d, s * 6.5], [-d, s * 6.5]]) { place(A.stoneLantern(M, { light: d % 28 === 20, seed: x * 3 + z }), x, z); circ(x, z, 0.5, 'post'); }
  }

  // --- South: Grand Plaza with fountain and statues (player gathering area)
  ctx.pave(-28, 28, 100, 150); ctx.reserve(-34, 34, 94, 156);
  if (!mdl('grand_fountain', 0, 125, 0, { kind: 'prop', scale: 0.95, sink: 0.05 })) { place(Q2.fountain({ r: 6, tiers: 2 }), 0, 125); circ(0, 125, 6.3, 'prop'); }
  for (const [x, z] of [[-22, 106], [22, 106], [-22, 144], [22, 144]]) { place(Q2.statue({ style: 'eastern', h: 4.5 }), x, z, Math.atan2(-x, 125 - z)); box(x, z, 1.3, 1.3, 0, 'prop'); }
  for (let i = 0; i < 8; i++) { const a = i / 8 * Math.PI * 2, x = Math.cos(a) * 15, z = 125 + Math.sin(a) * 15; place(Q2.benchTable(), x, z, -a); box(x, z, 1.1, 0.9, -a, 'prop'); }
  for (const s of [-1, 1]) { const b = A.bannerPole(M, { color: '#8e1f16', glyph: '聚', height: 9, seed: s * 7, side: -s }); place(b, s * 30, 98); circ(s * 30, 98, 0.3, 'post'); }
  ctx.label(0, 156, 'Grand Plaza');

  // --- North: imperial gardens with a pond, arched bridge, pagoda and the skill masters' training ground
  ctx.pave(-50, -14, -170, -84, 'garden'); ctx.reserve(-56, 56, -178, -78);
  const pond = { x: -32, z: -128, r: 11 };
  const pondMesh = new THREE.Mesh(new THREE.CircleGeometry(pond.r, 40), Q.water); pondMesh.rotation.x = -Math.PI / 2; pondMesh.position.set(pond.x, ctx.H(pond.x, pond.z) + 0.12, pond.z); ctx.scene.add(pondMesh);
  const rim = new THREE.Mesh(new THREE.TorusGeometry(pond.r, 0.35, 8, 48), Q.white); rim.rotation.x = Math.PI / 2; rim.position.copy(pondMesh.position); rim.position.y += 0.1; ctx.statics.add(rim);
  circ(pond.x + 5, pond.z, 6, 'water'); circ(pond.x - 5, pond.z, 6, 'water');
  const by0 = ctx.H(pond.x, pond.z - pond.r - 3), by1 = ctx.H(pond.x, pond.z + pond.r + 3);
  if (ctx.lib?.has('garden_bridge') && Math.abs(by0 - by1) < 0.6) {
    // marble bridge whose deck follows the walkable arched deck below
    ctx.lib.add('garden_bridge', pond.x, (by0 + by1) / 2 + 0.05, pond.z, Math.PI / 2);
  } else {
    const br = Q2.bridge({ length: pond.r * 2 + 6, width: 3, kind: 'stone', arch: 1.4, y0: by0, y1: by1 });
    br.position.set(pond.x, 0, pond.z); ctx.statics.add(br);
  }
  ctx.deck({ x: pond.x, z: pond.z, hx: 1.6, hz: pond.r + 3, yaw: 0, y0: ctx.H(pond.x, pond.z - pond.r - 3) + 0.05, y1: ctx.H(pond.x, pond.z + pond.r + 3) + 0.05, arch: 1.4 });
  for (let i = 0; i < 14; i++) { const a = i / 14 * Math.PI * 2; const x = pond.x + Math.cos(a) * (pond.r + 6), z = pond.z + Math.sin(a) * (pond.r + 6); if (Math.abs(x - pond.x) < 3) continue; const hd = new THREE.Mesh(new THREE.BoxGeometry(2.4, 1.1, 1), Q.hedge); hd.position.set(x, ctx.H(x, z) + 0.55, z); hd.rotation.y = -a; hd.castShadow = true; ctx.statics.add(hd); }
  if (!mdl('pagoda', -44, -160, 0, { kind: 'temple', scale: 0.72 })) { place(A.pagoda(M, { tiers: 5, base: 4.5 }), -44, -160); circ(-44, -160, 4.8, 'temple'); }
  ctx.trees([[-20, -150], [-46, -100], [-16, -104], [-50, -140]], 'blossom');
  // scholar's rocks of the garden (Poly Haven scans)
  for (const [x, z, id, yaw, sc] of [[-18, -134, 'ph_rock_a', 0.3, 1.3], [-46, -118, 'ph_rock_b', 1.2, 1.4], [-24, -114, 'ph_rock_b', 2.4, 1], [-40, -142, 'ph_rock_a', 4.1, 0.9], [-52, -126, 'ph_stump', 0.8, 0.9]]) mdl(id, x, z, yaw, { kind: 'prop', scale: sc, sink: 0.3 });
  // training ground
  ctx.pave(14, 52, -170, -90);
  // the Hall of Martial Arts is the palace of the city's governor
  const palace = mdl('eastern_palace', 33, -167, 0, { kind: 'temple', scale: 0.82, sink: 0.4 });
  if (!palace) { place(A.templeHall(M, { w: 14, d: 9, colH: 4, roofH: 3, tiers: 1 }), 33, -170, 0, -0.1); box(33, -170, 8.4, 5.9, 0, 'temple'); }
  for (let i = 0; i < 6; i++) { const x = 22 + (i % 3) * 12, z = (palace ? -136 : -150) + Math.floor(i / 3) * (palace ? 14 : 22); place(Q2.trainingDummy(), x, z, Math.PI); circ(x, z, 0.35, 'post'); }
  for (const s of [-1, 1]) { place(A.bannerPole(M, { color: '#1f4e7a', glyph: '武', height: 7, seed: s * 11, side: -s }), 33 + s * 12, -122); circ(33 + s * 12, -122, 0.3, 'post'); }
  ctx.label(-30, -150, 'Imperial Garden'); ctx.label(33, -100, 'Hall of Martial Arts');

  // --- North-east: Crescent Oasis gardens (the oasis itself is built by worldEnv)
  ctx.reserve(WORLD.oasis.x - 50, WORLD.oasis.x + 50, WORLD.oasis.z - 50, WORLD.oasis.z + 50);
  for (const [x, z] of [[150, -160], [80, -160], [160, -75]]) { place(A.templeHall(M, { w: 8, d: 6, colH: 3, roofH: 2.2, tiers: 1 }), x, z, Math.atan2(WORLD.oasis.x - x, WORLD.oasis.z - z), -0.1); box(x, z, 4.8, 3.9, Math.atan2(WORLD.oasis.x - x, WORLD.oasis.z - z), 'temple'); }

  // --- East: merchant street + Silk Exchange (player trading square)
  for (let i = 0; i < 8; i++) for (const s of [-1, 1]) {
    const x = 82 + i * 12, z = s * 11;
    place(P.marketStall(PM, { seed: 40 + i * 3 + (s > 0 ? 1 : 0) }), x, z, s < 0 ? 0 : Math.PI); box(x, z, 1.6, 1.3, s < 0 ? 0 : Math.PI, 'stall');
    // wares in front of the stalls: Poly Haven ceramics, baskets and stools
    const ware = ['ph_vase', 'ph_pot', 'ph_basket', 'ph_vase_b', 'ph_stool'][(i * 2 + (s > 0 ? 1 : 0)) % 5];
    mdl(ware, x + 2.4, z - s * 1.2, i, { kind: 'prop', collide: false, scale: ware === 'ph_stool' ? 1 : 1.6 });
  }
  ctx.pave(132, 176, 20, 56); ctx.reserve(126, 182, 14, 62);
  for (let i = 0; i < 10; i++) { const a = i / 10 * Math.PI * 2, x = 154 + Math.cos(a) * 14, z = 38 + Math.sin(a) * 12; place(P.marketStall(PM, { seed: 90 + i }), x, z, -a - Math.PI / 2); box(x, z, 1.6, 1.3, -a - Math.PI / 2, 'stall'); }
  place(Q2.crates(5), 154, 38); circ(154, 38, 1.8, 'prop');
  ctx.label(154, 62, 'Silk Exchange'); ctx.label(130, -18, 'Merchant Street');

  // --- South-east: portal plaza + inn quarter
  const po = CITIES.dunhuang.portal;
  ctx.pave(po.x - 16, po.x + 16, po.z - 12, po.z + 18); ctx.reserve(po.x - 20, po.x + 20, po.z - 16, po.z + 22);
  ctx.portal('dunhuang', po.x, po.z, 0, 'eastern');
  const innX = 150, innZ = 145;
  if (!mdl('eastern_house', innX, innZ, Math.PI, { kind: 'temple', scale: 1.35 })) { place(A.templeHall(M, { w: 18, d: 11, colH: 4, roofH: 3.4, tiers: 2 }), innX, innZ, Math.PI, -0.1); box(innX, innZ, 10.4, 7.2, 0, 'temple'); }
  ctx.reserve(innX - 26, innX + 26, innZ - 30, innZ + 14);
  for (let i = 0; i < 6; i++) { const x = innX - 15 + (i % 3) * 15, z = innZ - 20 + Math.floor(i / 3) * 6; place(Q2.benchTable(), x, z, 0); box(x, z, 1.1, 0.9, 0, 'prop'); }
  for (let i = 0; i < 6; i++) { const l = A.hangingLantern(M, { seed: i, light: i % 2 === 0, rope: 0.6 }); const lx = innX - 15 + i * 6; ctx.placeLoose(l, lx, innZ - 24, 0, 3.2); }
  ctx.label(innX, innZ + 14, 'Inn of the Nine Bells');
  for (let i = 0; i < 6; i++) mdl('ph_lantern', innX - 15 + (i % 3) * 15 + 0.6, innZ - 20 + Math.floor(i / 3) * 6, i, { kind: 'prop', collide: false, yOff: 0.78, scale: 1.3 });

  // --- South-west: storage district (warehouses, carts, crates)
  for (let i = 0; i < 6; i++) {
    const x = -160 + (i % 3) * 30, z = 90 + Math.floor(i / 3) * 38;
    place(P.adobeHouse(PM, M, { w: 16, d: 9, h: 5.5, seed: 300 + i, tiled: true }), x, z, 0, -0.05); box(x, z, 8, 4.5, 0, 'building');
    place(Q2.crates(300 + i), x + 6, z + 8); circ(x + 6, z + 8, 1.6, 'prop');
    for (let k = 0; k < 5; k++) mdl(['ph_barrel', 'ph_crate', 'ph_barrel_b', 'ph_crate_b', 'kk_sack'][k], x - 7 + k * 1.3, z + 5.6 + (k % 2) * 0.8, k * 1.3 + i, { kind: 'prop', collide: k < 4 });
    if (i % 2 === 0) { place(Q2.cart(), x - 6, z + 9, 0.4); box(x - 6, z + 9, 1.4, 1.0, 0.4, 'prop'); }
  }
  ctx.reserve(-185, -64, 70, 185); ctx.pave(-150, -120, 110, 125);
  ctx.label(-118, 172, 'Storage Quarter');

  // --- North-west: blacksmith district
  for (let i = 0; i < 4; i++) {
    const x = -160 + (i % 2) * 40, z = -150 + Math.floor(i / 2) * 50;
    place(Q2.forge(), x, z, Math.PI / 2); box(x, z, 1.3, 1.0, Math.PI / 2, 'prop');
    if (!mdl('adobe_house', x - 11, z, Math.PI / 2, { scale: 0.9 })) { place(P.adobeHouse(PM, M, { w: 9, d: 7, h: 4.5, seed: 400 + i }), x - 10, z, Math.PI / 2, -0.05); box(x - 10, z, 4.5, 3.5, Math.PI / 2, 'building'); }
    mdl('ph_bucket', x + 2.2, z + 1.2, i, { kind: 'prop', collide: false });
  }
  ctx.reserve(-185, -64, -185, -70);
  ctx.label(-130, -176, 'Forge Row');

  // --- West: herbalists' lane
  for (let i = 0; i < 6; i++) for (const s of [-1, 1]) { const x = -84 - i * 14, z = s * 11; place(P.marketStall(PM, { seed: 140 + i * 5 + s }), x, z, s < 0 ? 0 : Math.PI); box(x, z, 1.6, 1.3, s < 0 ? 0 : Math.PI, 'stall'); }
  ctx.label(-128, 22, "Herbalists' Lane");

  // fill remaining blocks with houses and trees
  ctx.fillHouses(-S + 8, S - 8, -S + 8, S - 8, (x, z) => Math.abs(x) < inner + 10 && Math.abs(z) < inner + 10, 'adobe');
}

// ------------------------------------------------------------------ Aurelion
export function buildAurelion(ctx) {
  const { place, box, circ, rnd } = ctx;
  const Q = Q2.materials2();
  const C = CITIES.aurelion, S = C.half, gate = 9, cx0 = C.x, cz0 = C.z;
  const wall = (len, h = 10, t = 3.2) => {
    const g = new THREE.Group();
    const b = new THREE.Mesh(new THREE.BoxGeometry(len, h, t), Q.white); b.position.y = h / 2; b.castShadow = b.receiveShadow = true; g.add(b);
    const n = Math.floor(len / 2.4);
    for (let i = 0; i < n; i++) for (const s of [-1, 1]) { const m = new THREE.Mesh(new THREE.BoxGeometry(1.1, 1.1, 0.8), Q.white); m.position.set(-len / 2 + 1.2 + i * (len - 2.4) / Math.max(1, n - 1), h + 0.55, s * t * 0.35); m.castShadow = true; g.add(m); }
    return g;
  };
  const segLen = S - gate;
  const mdl = ctx.model;
  // outward-facing yaw of each side (library walls face +Z = outside)
  const outYaw = (dx, dz) => (dz < 0 ? Math.PI : dz > 0 ? 0 : dx < 0 ? -Math.PI / 2 : Math.PI / 2);
  const castleWalls = ctx.lib && ctx.lib.has('curtain_wall') && ctx.lib.has('gatehouse') && ctx.lib.has('wall_tower_round');
  for (const [dx, dz, yaw] of [[0, -S, 0], [0, S, 0], [-S, 0, Math.PI / 2], [S, 0, Math.PI / 2]]) {
    const cx = cx0 + dx, cz = cz0 + dz;
    if (castleWalls) {
      // Blender curtain walls (20 m modules), round towers mid-run, a gatehouse over each road
      const oy = outYaw(dx, dz);
      for (const side of [-1, 1]) {
        for (let k = 0; k < 7; k++) {
          const off = side * (gate + 4 + 10 + k * 19.6), x = cx + (yaw ? 0 : off), z = cz + (yaw ? off : 0);
          mdl('curtain_wall', x, z, oy, { kind: 'wall', sink: 0.6 });
        }
        const m = side * (gate + 74), mx = cx + (yaw ? 0 : m), mz = cz + (yaw ? m : 0);
        mdl('wall_tower_round', mx, mz, oy, { kind: 'wall', sink: 0.5 });
      }
      mdl('gatehouse', cx, cz, oy, { kind: 'wall', sink: 0.4 });
      const g = (lat) => ({ x: cx + (yaw ? (dx > 0 ? -9 : 9) : lat), z: cz + (yaw ? lat : (dz > 0 ? -9 : 9)) });
      for (const lat of [-3.6, 3.6]) { const q = g(lat); ctx.guards.push({ x: q.x, z: q.z, yaw: Math.atan2(-dx, -dz) + Math.PI, western: true }); }
      continue;
    }
    for (const side of [-1, 1]) {
      const off = side * (gate + segLen / 2), x = cx + (yaw ? 0 : off), z = cz + (yaw ? off : 0);
      place(wall(segLen), x, z, yaw, -1); box(x, z, yaw ? 1.6 : segLen / 2, yaw ? segLen / 2 : 1.6, 0, 'wall');
      const tx = cx + (yaw ? 0 : side * (gate + 3)), tz = cz + (yaw ? side * (gate + 3) : 0);
      place(Q2.conicalTower({ r: 3.2, h: 15 }), tx, tz, 0, -1); circ(tx, tz, 3.4, 'wall');
    }
    // gate arch
    const arch = new THREE.Group();
    const top = new THREE.Mesh(new THREE.BoxGeometry(gate * 2 + 1, 3, 3.6), Q.white); top.position.y = 11; top.castShadow = true; arch.add(top);
    const crest = new THREE.Mesh(new THREE.PlaneGeometry(4, 5), Q.banner); crest.position.set(0, 7.5, 1.85); arch.add(crest);
    place(arch, cx, cz, yaw);
    ctx.guards.push({ x: cx + (yaw ? (dx > 0 ? -4 : 4) : -5.5), z: cz + (yaw ? -5.5 : (dz > 0 ? -4 : 4)), yaw: Math.atan2(-dx, -dz) + Math.PI, western: true });
    ctx.guards.push({ x: cx + (yaw ? (dx > 0 ? -4 : 4) : 5.5), z: cz + (yaw ? 5.5 : (dz > 0 ? -4 : 4)), yaw: Math.atan2(-dx, -dz) + Math.PI, western: true });
  }
  for (const [dx, dz] of [[-S, -S], [S, -S], [-S, S], [S, S]]) {
    if (castleWalls) { mdl('wall_tower_round', cx0 + dx, cz0 + dz, Math.atan2(dx, dz), { kind: 'wall', scale: 1.3, sink: 0.6 }); continue; }
    place(Q2.conicalTower({ r: 5, h: 18, roof: 'slate' }), cx0 + dx, cz0 + dz, 0, -1); circ(cx0 + dx, cz0 + dz, 5.2, 'wall');
  }
  ctx.label(cx0, cz0 - S - 12, 'North Gate'); ctx.label(cx0, cz0 + S + 12, 'South Gate'); ctx.label(cx0 - S - 14, cz0, 'West Gate'); ctx.label(cx0 + S + 14, cz0, 'East Gate');

  // cobbled avenues + central plaza
  ctx.pave(cx0 - 5, cx0 + 5, cz0 - S, cz0 + S, 'cobble'); ctx.pave(cx0 - S, cx0 + S, cz0 - 5, cz0 + 5, 'cobble');
  ctx.pave(cx0 - 34, cx0 + 34, cz0 - 34, cz0 + 34, 'cobble');
  ctx.reserve(cx0 - 12, cx0 + 12, cz0 - S, cz0 + S); ctx.reserve(cx0 - S, cx0 + S, cz0 - 12, cz0 + 12); ctx.reserve(cx0 - 40, cx0 + 40, cz0 - 40, cz0 + 40);
  if (!mdl('grand_fountain', cx0, cz0, 0, { kind: 'prop', scale: 1.2, sink: 0.05 })) { place(Q2.fountain({ r: 8, tiers: 3, marble: true }), cx0, cz0); circ(cx0, cz0, 8.3, 'prop'); }
  for (const [dx, dz] of [[-26, -26], [26, -26], [-26, 26], [26, 26]]) {
    const yaw = Math.atan2(-dx, -dz), statue = dz < 0 ? 'ph_gothic_statue' : 'ph_horse_statue';
    if (ctx.lib?.has(statue) && ctx.lib.has('obelisk')) {
      // marble statue on a stepped plinth, obelisks behind it
      place(plinth(Q), cx0 + dx, cz0 + dz, yaw);
      mdl(statue, cx0 + dx, cz0 + dz, yaw, { kind: 'prop', yOff: 1.1, scale: 1.25, collide: false });
      box(cx0 + dx, cz0 + dz, 2.2, 2.2, yaw, 'prop');
      const ox = cx0 + dx * 1.25, oz = cz0 + dz * 1.25;
      mdl('obelisk', ox, oz, yaw, { kind: 'prop', scale: 0.8 });
      continue;
    }
    place(Q2.statue({ style: 'western', h: 5 }), cx0 + dx, cz0 + dz, Math.atan2(-dx, -dz)); box(cx0 + dx, cz0 + dz, 1.3, 1.3, 0, 'prop');
  }
  // triumphal arch on the cathedral avenue, lamps along the avenues
  mdl('triumphal_arch', cx0, cz0 - 50, 0, { kind: 'wall' });
  for (let d = 46; d < S - 14; d += 16) for (const sd of [-1, 1]) for (const [x, z] of [[cx0 + sd * 6.6, cz0 + d], [cx0 + sd * 6.6, cz0 - d], [cx0 + d, cz0 + sd * 6.6], [cx0 - d, cz0 + sd * 6.6]]) {
    if (Math.abs(z - (cz0 - 50)) < 4 && Math.abs(x - cx0) < 9) continue;
    mdl('street_lamp', x, z, 0, { kind: 'post', scale: 1.15 });
  }
  for (let i = 0; i < 12; i++) { const a = i / 12 * Math.PI * 2; const x = cx0 + Math.cos(a) * 18, z = cz0 + Math.sin(a) * 18; if (Math.abs(Math.cos(a)) > 0.95 || Math.abs(Math.sin(a)) > 0.95) continue; place(Q2.benchTable(), x, z, -a); box(x, z, 1.1, 0.9, -a, 'prop'); }
  ctx.label(cx0, cz0 + 40, 'Sun Plaza');

  // portal court (south avenue)
  const po = C.portal;
  ctx.pave(po.x - 16, po.x + 16, po.z - 12, po.z + 18, 'cobble'); ctx.reserve(po.x - 20, po.x + 20, po.z - 16, po.z + 22);
  ctx.portal('aurelion', po.x, po.z, 0, 'western');

  // cathedral (north)
  if (mdl('cathedral', cx0, cz0 - 92, 0, { kind: 'temple', sink: 0.3 })) {
    ctx.pave(cx0 - 20, cx0 + 20, cz0 - 70, cz0 - 56, 'cobble');
    for (const sd of [-1, 1]) { place(plinth(Q), cx0 + sd * 9, cz0 - 64, 0); mdl('ph_lion_head', cx0 + sd * 9, cz0 - 64, 0, { yOff: 1.1, scale: 1.4, collide: false }); box(cx0 + sd * 9, cz0 - 64, 1.8, 1.8, 0, 'prop'); }
    ctx.reserve(cx0 - 28, cx0 + 28, cz0 - 124, cz0 - 56);
    ctx.label(cx0, cz0 - 128, 'Cathedral of Dawn');
  } else {
    const cath = Q2.gabledHouse({ w: 30, d: 16, h: 9, floors: 1, roof: 'slate', seed: 77 });
    place(cath, cx0, cz0 - 80, 0); box(cx0, cz0 - 80, 15, 8, 0, 'temple');
    place(Q2.conicalTower({ r: 4.2, h: 26 }), cx0, cz0 - 66); circ(cx0, cz0 - 66, 4.4, 'temple');
    ctx.reserve(cx0 - 22, cx0 + 22, cz0 - 100, cz0 - 58);
    ctx.label(cx0, cz0 - 104, 'Cathedral of Dawn');
  }

  // royal keep (north-east) with its barracks, siege engines on display and banners
  if (mdl('grand_keep', cx0 + 92, cz0 - 98, 0, { kind: 'wall', sink: 0.8 })) {
    ctx.pave(cx0 + 80, cx0 + 104, cz0 - 76, cz0 - 58, 'cobble');
    ctx.reserve(cx0 + 64, cx0 + 124, cz0 - 128, cz0 - 56);
    mdl('kk_barracks', cx0 + 132, cz0 - 70, -Math.PI / 2, { kind: 'building', scale: 0.9 });
    ctx.reserve(cx0 + 124, cx0 + 142, cz0 - 82, cz0 - 58);
    for (let i = 0; i < 3; i++) mdl('kk_tent', cx0 + 126 + i * 6, cz0 - 98, Math.PI, { kind: 'prop', scale: 1.3 });
    mdl('kk_weaponrack', cx0 + 134, cz0 - 88, Math.PI, { kind: 'prop', scale: 1.4 });
    ctx.reserve(cx0 + 120, cx0 + 146, cz0 - 104, cz0 - 82);
    mdl('kn_catapult', cx0 + 70, cz0 - 66, 0.4, { kind: 'prop' });
    mdl('kn_ballista', cx0 + 114, cz0 - 66, -0.4, { kind: 'prop' });
    for (const s2 of [-1, 1]) mdl('kn_flag_banner', cx0 + 92 + s2 * 11, cz0 - 62, 0, { kind: 'post', collide: false });
    ctx.label(cx0 + 92, cz0 - 132, 'Royal Keep');
  }

  // market square (east)
  ctx.pave(cx0 + 52, cx0 + 108, cz0 - 46, cz0 - 14, 'cobble'); ctx.reserve(cx0 + 46, cx0 + 114, cz0 - 52, cz0 - 8);
  const hall = mdl('market_hall', cx0 + 80, cz0 - 30, 0, { kind: 'building' });
  for (let i = 0; i < 10; i++) {
    const x = cx0 + 58 + (i % 5) * 11, z = cz0 - 40 + Math.floor(i / 5) * 20, yaw = Math.floor(i / 5) ? Math.PI : 0;
    if (hall && Math.abs(x - (cx0 + 80)) < 14) continue;
    if (!mdl(i % 2 ? 'kn_stall_green' : 'kn_stall', x, z, yaw, { kind: 'stall', scale: 1.2 })) { place(P.marketStall(ctx.PM, { seed: 500 + i }), x, z, yaw); box(x, z, 1.6, 1.3, 0, 'stall'); }
  }
  if (hall) {
    const r2 = rnd;
    for (let i = 0; i < 14; i++) {
      const id = ['ph_barrel', 'ph_barrel_b', 'ph_crate', 'ph_crate_b', 'kk_sack', 'ph_basket', 'ph_bucket'][i % 7];
      const x = cx0 + 56 + r2() * 50, z = cz0 - 44 + (r2() < 0.5 ? 0 : 28) + r2() * 2;
      mdl(id, x, z, r2() * 6.28, { kind: 'prop', collide: id.includes('barrel') || id.includes('crate') });
    }
    mdl('kn_cart', cx0 + 104, cz0 - 24, 1.2, { kind: 'prop' });
    for (const [bx, bz] of [[-10.5, -6.5], [10.5, -6.5], [-10.5, 6.5], [10.5, 6.5]]) mdl('kn_banner_red', cx0 + 80 + bx, cz0 - 30 + bz, bx < 0 ? -Math.PI / 2 : Math.PI / 2, { kind: 'post', collide: false });
    mdl('kk_wheelbarrow', cx0 + 57, cz0 - 22, 2.2, { kind: 'prop' });
  }
  ctx.label(cx0 + 80, cz0 - 52, 'Market Square');

  // smithy quarter (north-west), alchemist & bank (south)
  for (let i = 0; i < 3; i++) { const x = cx0 - 110 + i * 22, z = cz0 - 60; place(Q2.forge(), x, z, 0); box(x, z, 1.3, 1, 0, 'prop'); }
  if (mdl('kk_blacksmith', cx0 - 88, cz0 - 82, 0, { kind: 'building', scale: 0.95 })) {
    mdl('kk_weaponrack', cx0 - 100, cz0 - 70, 0, { kind: 'prop', scale: 1.4 });
    mdl('kk_weaponrack', cx0 - 76, cz0 - 70, 0, { kind: 'prop', scale: 1.4 });
    for (let i = 0; i < 4; i++) mdl(i % 2 ? 'ph_barrel_b' : 'ph_barrel', cx0 - 118 + i * 1.1, cz0 - 52 + (i % 2) * 0.9, i, { kind: 'prop' });
    ctx.reserve(cx0 - 102, cx0 - 74, cz0 - 96, cz0 - 70);
  }
  ctx.reserve(cx0 - 125, cx0 - 50, cz0 - 75, cz0 - 45);
  ctx.label(cx0 - 88, cz0 - 78, "Smiths' Quarter");
  const civic = { 'Bank of Aurelion': ['guild_hall', 0.95], Alchemist: ['merchant_hall', 0.85] };
  for (const [x, z, w, d, lbl] of [[cx0 - 70, cz0 + 60, 14, 10, 'Bank of Aurelion'], [cx0 + 60, cz0 + 60, 12, 9, 'Alchemist']]) {
    const [id, sc] = civic[lbl];
    if (ctx.lib?.has(id)) {
      const [hx, hz] = ctx.lib.half(id, sc);
      mdl(id, x, z, Math.PI, { kind: 'building', scale: sc });
      if (id === 'guild_hall') for (const sd of [-1, 1]) { place(plinth(Q), x + sd * 5, z - hz - 2.5, 0); mdl('ph_bust', x + sd * 5, z - hz - 2.5, Math.PI, { yOff: 1.1, scale: 1.3, collide: false }); box(x + sd * 5, z - hz - 2.5, 1.8, 1.8, 0, 'prop'); }
      ctx.reserve(x - hx - 5, x + hx + 5, z - hz - 6, z + hz + 6); ctx.label(x, z - hz - 6, lbl);
      continue;
    }
    place(Q2.gabledHouse({ w, d, h: 5, floors: 2, roof: 'terracotta', seed: x }), x, z, Math.PI); box(x, z, w / 2 + 0.3, d / 2 + 0.3, Math.PI, 'building');
    ctx.reserve(x - w / 2 - 6, x + w / 2 + 6, z - d / 2 - 6, z + d / 2 + 10); ctx.label(x, z - d / 2 - 6, lbl);
  }
  // tavern and well off the plaza
  if (mdl('kk_tavern', cx0 - 52, cz0 + 26, Math.PI / 2, { kind: 'building', scale: 1.05 })) {
    mdl('kk_well', cx0 - 52, cz0 + 44, 0, { kind: 'prop' });
    for (let i = 0; i < 3; i++) mdl('ph_bench', cx0 - 44, cz0 + 20 + i * 4, -Math.PI / 2, { kind: 'prop', scale: 1.4 });
    ctx.reserve(cx0 - 62, cx0 - 40, cz0 + 16, cz0 + 50); ctx.label(cx0 - 52, cz0 + 54, 'The Gilded Tankard');
    for (const lz of [18, 34]) mdl('kn_lantern', cx0 - 41, cz0 + lz, 0, { kind: 'post', scale: 0.9 });
  }
  // windmill and a little garden of rocks and old stumps in the south-west corner
  if (mdl('kk_windmill', cx0 - 122, cz0 + 120, 0.6, { kind: 'building', scale: 1.1 })) {
    ctx.reserve(cx0 - 140, cx0 - 104, cz0 + 102, cz0 + 140);
    mdl('ph_rock_a', cx0 - 108, cz0 + 132, 0.4, { kind: 'prop', scale: 1.2 });
    mdl('ph_stump', cx0 - 112, cz0 + 108, 1.1, { kind: 'prop', collide: false });
    for (let i = 0; i < 4; i++) mdl('kk_sack', cx0 - 116 + i * 0.9, cz0 + 116, i, { kind: 'prop', collide: false });
  }
  ctx.fillHouses(cx0 - S + 8, cx0 + S - 8, cz0 - S + 8, cz0 + S - 8, () => false, 'gabled');
}

function plinth(Q) {
  const g = new THREE.Group();
  for (const [w, h, y] of [[3.6, 0.5, 0], [3.0, 0.6, 0.5]]) { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, w), Q.white); m.position.y = y + h / 2; m.castShadow = m.receiveShadow = true; g.add(m); }
  return g;
}
