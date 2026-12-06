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
  place(Q2.fountain({ r: 6, tiers: 2 }), 0, 125); circ(0, 125, 6.3, 'prop');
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
  const br = Q2.bridge({ length: pond.r * 2 + 6, width: 3, kind: 'stone', arch: 1.4, y0: ctx.H(pond.x, pond.z - pond.r - 3), y1: ctx.H(pond.x, pond.z + pond.r + 3) });
  br.position.set(pond.x, 0, pond.z); ctx.statics.add(br);
  ctx.deck({ x: pond.x, z: pond.z, hx: 1.6, hz: pond.r + 3, yaw: 0, y0: ctx.H(pond.x, pond.z - pond.r - 3) + 0.05, y1: ctx.H(pond.x, pond.z + pond.r + 3) + 0.05, arch: 1.4 });
  for (let i = 0; i < 14; i++) { const a = i / 14 * Math.PI * 2; const x = pond.x + Math.cos(a) * (pond.r + 6), z = pond.z + Math.sin(a) * (pond.r + 6); if (Math.abs(x - pond.x) < 3) continue; const hd = new THREE.Mesh(new THREE.BoxGeometry(2.4, 1.1, 1), Q.hedge); hd.position.set(x, ctx.H(x, z) + 0.55, z); hd.rotation.y = -a; hd.castShadow = true; ctx.statics.add(hd); }
  place(A.pagoda(M, { tiers: 5, base: 4.5 }), -44, -160); circ(-44, -160, 4.8, 'temple');
  ctx.trees([[-20, -150], [-46, -100], [-16, -104], [-50, -140]], 'blossom');
  // training ground
  ctx.pave(14, 52, -170, -90);
  for (let i = 0; i < 6; i++) { const x = 22 + (i % 3) * 12, z = -150 + Math.floor(i / 3) * 22; place(Q2.trainingDummy(), x, z, Math.PI); circ(x, z, 0.35, 'post'); }
  place(A.templeHall(M, { w: 14, d: 9, colH: 4, roofH: 3, tiers: 1 }), 33, -170, 0, -0.1); box(33, -170, 8.4, 5.9, 0, 'temple');
  for (const s of [-1, 1]) { place(A.bannerPole(M, { color: '#1f4e7a', glyph: '武', height: 7, seed: s * 11, side: -s }), 33 + s * 12, -122); circ(33 + s * 12, -122, 0.3, 'post'); }
  ctx.label(-30, -150, 'Imperial Garden'); ctx.label(33, -100, 'Hall of Martial Arts');

  // --- North-east: Crescent Oasis gardens (the oasis itself is built by worldEnv)
  ctx.reserve(WORLD.oasis.x - 50, WORLD.oasis.x + 50, WORLD.oasis.z - 50, WORLD.oasis.z + 50);
  for (const [x, z] of [[150, -160], [80, -160], [160, -75]]) { place(A.templeHall(M, { w: 8, d: 6, colH: 3, roofH: 2.2, tiers: 1 }), x, z, Math.atan2(WORLD.oasis.x - x, WORLD.oasis.z - z), -0.1); box(x, z, 4.8, 3.9, Math.atan2(WORLD.oasis.x - x, WORLD.oasis.z - z), 'temple'); }

  // --- East: merchant street + Silk Exchange (player trading square)
  for (let i = 0; i < 8; i++) for (const s of [-1, 1]) {
    const x = 82 + i * 12, z = s * 11;
    place(P.marketStall(PM, { seed: 40 + i * 3 + (s > 0 ? 1 : 0) }), x, z, s < 0 ? 0 : Math.PI); box(x, z, 1.6, 1.3, s < 0 ? 0 : Math.PI, 'stall');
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
  place(A.templeHall(M, { w: 18, d: 11, colH: 4, roofH: 3.4, tiers: 2 }), innX, innZ, Math.PI, -0.1); box(innX, innZ, 10.4, 7.2, 0, 'temple');
  ctx.reserve(innX - 26, innX + 26, innZ - 30, innZ + 14);
  for (let i = 0; i < 6; i++) { const x = innX - 15 + (i % 3) * 15, z = innZ - 20 + Math.floor(i / 3) * 6; place(Q2.benchTable(), x, z, 0); box(x, z, 1.1, 0.9, 0, 'prop'); }
  for (let i = 0; i < 6; i++) { const l = A.hangingLantern(M, { seed: i, light: i % 2 === 0, rope: 0.6 }); const lx = innX - 15 + i * 6; ctx.placeLoose(l, lx, innZ - 24, 0, 3.2); }
  ctx.label(innX, innZ + 14, 'Inn of the Nine Bells');

  // --- South-west: storage district (warehouses, carts, crates)
  for (let i = 0; i < 6; i++) {
    const x = -160 + (i % 3) * 30, z = 90 + Math.floor(i / 3) * 38;
    place(P.adobeHouse(PM, M, { w: 16, d: 9, h: 5.5, seed: 300 + i, tiled: true }), x, z, 0, -0.05); box(x, z, 8, 4.5, 0, 'building');
    place(Q2.crates(300 + i), x + 6, z + 8); circ(x + 6, z + 8, 1.6, 'prop');
    if (i % 2 === 0) { place(Q2.cart(), x - 6, z + 9, 0.4); box(x - 6, z + 9, 1.4, 1.0, 0.4, 'prop'); }
  }
  ctx.reserve(-185, -64, 70, 185); ctx.pave(-150, -120, 110, 125);
  ctx.label(-118, 172, 'Storage Quarter');

  // --- North-west: blacksmith district
  for (let i = 0; i < 4; i++) {
    const x = -160 + (i % 2) * 40, z = -150 + Math.floor(i / 2) * 50;
    place(Q2.forge(), x, z, Math.PI / 2); box(x, z, 1.3, 1.0, Math.PI / 2, 'prop');
    place(P.adobeHouse(PM, M, { w: 9, d: 7, h: 4.5, seed: 400 + i }), x - 10, z, Math.PI / 2, -0.05); box(x - 10, z, 4.5, 3.5, Math.PI / 2, 'building');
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
  for (const [dx, dz, yaw] of [[0, -S, 0], [0, S, 0], [-S, 0, Math.PI / 2], [S, 0, Math.PI / 2]]) {
    const cx = cx0 + dx, cz = cz0 + dz;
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
  for (const [dx, dz] of [[-S, -S], [S, -S], [-S, S], [S, S]]) { place(Q2.conicalTower({ r: 5, h: 18, roof: 'slate' }), cx0 + dx, cz0 + dz, 0, -1); circ(cx0 + dx, cz0 + dz, 5.2, 'wall'); }
  ctx.label(cx0, cz0 - S - 12, 'North Gate'); ctx.label(cx0, cz0 + S + 12, 'South Gate'); ctx.label(cx0 - S - 14, cz0, 'West Gate'); ctx.label(cx0 + S + 14, cz0, 'East Gate');

  // cobbled avenues + central plaza
  ctx.pave(cx0 - 5, cx0 + 5, cz0 - S, cz0 + S, 'cobble'); ctx.pave(cx0 - S, cx0 + S, cz0 - 5, cz0 + 5, 'cobble');
  ctx.pave(cx0 - 34, cx0 + 34, cz0 - 34, cz0 + 34, 'cobble');
  ctx.reserve(cx0 - 12, cx0 + 12, cz0 - S, cz0 + S); ctx.reserve(cx0 - S, cx0 + S, cz0 - 12, cz0 + 12); ctx.reserve(cx0 - 40, cx0 + 40, cz0 - 40, cz0 + 40);
  place(Q2.fountain({ r: 8, tiers: 3, marble: true }), cx0, cz0); circ(cx0, cz0, 8.3, 'prop');
  for (const [dx, dz] of [[-26, -26], [26, -26], [-26, 26], [26, 26]]) { place(Q2.statue({ style: 'western', h: 5 }), cx0 + dx, cz0 + dz, Math.atan2(-dx, -dz)); box(cx0 + dx, cz0 + dz, 1.3, 1.3, 0, 'prop'); }
  for (let i = 0; i < 12; i++) { const a = i / 12 * Math.PI * 2; const x = cx0 + Math.cos(a) * 18, z = cz0 + Math.sin(a) * 18; if (Math.abs(Math.cos(a)) > 0.95 || Math.abs(Math.sin(a)) > 0.95) continue; place(Q2.benchTable(), x, z, -a); box(x, z, 1.1, 0.9, -a, 'prop'); }
  ctx.label(cx0, cz0 + 40, 'Sun Plaza');

  // portal court (south avenue)
  const po = C.portal;
  ctx.pave(po.x - 16, po.x + 16, po.z - 12, po.z + 18, 'cobble'); ctx.reserve(po.x - 20, po.x + 20, po.z - 16, po.z + 22);
  ctx.portal('aurelion', po.x, po.z, 0, 'western');

  // cathedral (north)
  const cath = Q2.gabledHouse({ w: 30, d: 16, h: 9, floors: 1, roof: 'slate', seed: 77 });
  place(cath, cx0, cz0 - 80, 0); box(cx0, cz0 - 80, 15, 8, 0, 'temple');
  place(Q2.conicalTower({ r: 4.2, h: 26 }), cx0, cz0 - 66); circ(cx0, cz0 - 66, 4.4, 'temple');
  ctx.reserve(cx0 - 22, cx0 + 22, cz0 - 100, cz0 - 58);
  ctx.label(cx0, cz0 - 104, 'Cathedral of Dawn');

  // market square (east)
  ctx.pave(cx0 + 52, cx0 + 108, cz0 - 46, cz0 - 14, 'cobble'); ctx.reserve(cx0 + 46, cx0 + 114, cz0 - 52, cz0 - 8);
  for (let i = 0; i < 10; i++) { const x = cx0 + 58 + (i % 5) * 11, z = cz0 - 40 + Math.floor(i / 5) * 20; place(P.marketStall(ctx.PM, { seed: 500 + i }), x, z, Math.floor(i / 5) ? Math.PI : 0); box(x, z, 1.6, 1.3, 0, 'stall'); }
  ctx.label(cx0 + 80, cz0 - 52, 'Market Square');

  // smithy quarter (north-west), alchemist & bank (south)
  for (let i = 0; i < 3; i++) { const x = cx0 - 110 + i * 22, z = cz0 - 60; place(Q2.forge(), x, z, 0); box(x, z, 1.3, 1, 0, 'prop'); }
  ctx.reserve(cx0 - 125, cx0 - 50, cz0 - 75, cz0 - 45);
  ctx.label(cx0 - 88, cz0 - 78, "Smiths' Quarter");
  for (const [x, z, w, d, lbl] of [[cx0 - 70, cz0 + 60, 14, 10, 'Bank of Aurelion'], [cx0 + 60, cz0 + 60, 12, 9, 'Alchemist']]) {
    place(Q2.gabledHouse({ w, d, h: 5, floors: 2, roof: 'terracotta', seed: x }), x, z, Math.PI); box(x, z, w / 2 + 0.3, d / 2 + 0.3, Math.PI, 'building');
    ctx.reserve(x - w / 2 - 6, x + w / 2 + 6, z - d / 2 - 6, z + d / 2 + 10); ctx.label(x, z - d / 2 - 6, lbl);
  }
  ctx.fillHouses(cx0 - S + 8, cx0 + S - 8, cz0 - S + 8, cz0 + S - 8, () => false, 'gabled');
}
