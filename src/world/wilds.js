// The open world between the capitals: settlements, camps, ruins, mines,
// rest points, signposts, wreckage, rocks, and interactive objects (herbs, ore,
// fishing spots, treasure chests, inscriptions, campfires).
import * as THREE from 'three';
import * as P from './props.js';
import * as Q2 from './props2.js';
import { SETTLEMENTS, ZONES, ROADS, LAKES } from '../logic/zones.js';
import { RIVER_DATA, dominantStyle } from './terrain.js';
import { mulberry32 } from '../utils.js';

export const LORE = {
  kelan: 'Here stood Kelan, jewel of the western sands, until the dunes rose in a single night. Its bells still ring beneath the sand.',
  qilianTemple: 'Travellers who cross the pass leave a stone for the mountain spirit. The colossus guarding it was carved by monks who never returned.',
  hazarFort: 'Fort Hazar held the river crossing for three hundred years. Its last commander swore his garrison would never leave — and they did not.',
  moonwell: 'Drink when the moon is full and you will hear the voices of the first caravan.',
  sunfall: 'When the sun-temple fell, its light broke into shards. The guardians still search for every one of them.',
  falls: 'Pine Falls: the hunters say the water never freezes because a dragon sleeps beneath the pool.',
  willowford: 'Willowford — founded by ferrymen before the Jade River Bridge was built.',
  ashVillage: 'The village burned in a single night. The cultists claim the fire was a gift.',
  hollow: 'A hermit lived here for forty years, collecting what the swamp gave up.',
};

export function buildWilds(ctx) {
  const { place, box, circ, H, hf, rnd } = ctx;
  const Q = Q2.materials2();
  const inter = ctx.interactables;
  const add = (kind, x, z, obj, extra = {}) => { const it = { id: `${kind}:${Math.round(x)},${Math.round(z)}`, kind, x, z, y: H(x, z), obj, ...extra }; inter.push(it); return it; };

  const settlement = (s) => {
    const { x, z } = s, r = mulberry32(Math.round(x * 3 + z));
    const ring = (n, rad, fn) => { for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2 + r() * 0.3; fn(x + Math.cos(a) * rad, z + Math.sin(a) * rad, a, i); } };
    ctx.label(x, z - 22, s.name);
    ctx.mapFeatures.settlements.push({ x, z, name: s.name, kind: s.kind });
    switch (s.kind) {
      case 'village': {
        ring(8, 22, (hx, hz, a, i) => { const yaw = -a - Math.PI / 2; place(Q2.gabledHouse({ w: 6 + r() * 2, d: 5, h: 3.2, floors: i % 3 ? 1 : 2, roof: i % 2 ? 'thatch' : 'terracotta', seed: i + 11 }), hx, hz, yaw, -0.2); box(hx, hz, 3.8, 3, yaw, 'building'); });
        place(P.well(ctx.PM, ctx.M), x, z); circ(x, z, 1.4, 'prop');
        for (let i = 0; i < 4; i++) { const fx = x + 30 + i * 6, fz = z + 26; const field = new THREE.Mesh(new THREE.PlaneGeometry(5, 18, 1, 6), i % 2 ? Q.herb : Q.straw); field.rotation.x = -Math.PI / 2; field.position.set(fx, H(fx, fz) + 0.08, fz); ctx.statics.add(field); }
        place(Q2.fence(26), x + 39, z + 16); place(Q2.fence(26), x + 39, z + 36);
        // watermill on the nearest river bank
        const rv = nearestRiverPoint(x, z);
        if (rv && rv.d < 120) { const mx = rv.x + rv.nx * (rv.w / 2 + 5), mz = rv.z + rv.nz * (rv.w / 2 + 5); place(Q2.watermill(), mx, mz, Math.atan2(-rv.nx, -rv.nz) + Math.PI / 2, -0.3); box(mx, mz, 3.8, 3.3, Math.atan2(-rv.nx, -rv.nz) + Math.PI / 2, 'building'); ctx.label(mx, mz + 10, 'Watermill'); }
        add('stele', x + 6, z - 8, place(Q2.stele(), x + 6, z - 8, 0.3), { lore: LORE.willowford, title: 'Village Stone' });
        break;
      }
      case 'outpost': {
        place(P.watchTower(ctx.PM, ctx.M, { h: 12, s: 5 }), x, z, 0, -1); box(x, z, 2.5, 2.5, 0, 'wall');
        for (const [dx, dz, yaw, len] of [[0, -14, 0, 24], [0, 14, 0, 24], [-12, 0, Math.PI / 2, 22]]) { place(Q2.palisade(len), x + dx, z + dz, yaw); box(x + dx, z + dz, yaw ? 0.4 : len / 2, yaw ? len / 2 : 0.4, 0, 'wall'); }
        place(Q2.tent({}), x - 6, z + 7, 0.2); box(x - 6, z + 7, 1.6, 2, 0.2, 'prop');
        place(Q2.tent({ red: true }), x + 6, z + 7, -0.2); box(x + 6, z + 7, 1.6, 2, -0.2, 'prop');
        break;
      }
      case 'camp': {
        ring(4, 9, (hx, hz, a, i) => { place(Q2.tent({ red: i === 2 }), hx, hz, -a + Math.PI / 2); box(hx, hz, 1.6, 2, -a + Math.PI / 2, 'prop'); });
        place(Q2.crates(x), x + 4, z - 6); circ(x + 4, z - 6, 1.4, 'prop');
        break;
      }
      case 'banditCamp': {
        ring(6, 18, (hx, hz, a) => { place(Q2.palisade(14), hx, hz, -a + Math.PI / 2); box(hx, hz, 7, 0.4, -a + Math.PI / 2, 'wall'); });
        ring(5, 9, (hx, hz, a) => { place(Q2.tent({ red: true }), hx, hz, -a + Math.PI / 2); box(hx, hz, 1.6, 2, -a + Math.PI / 2, 'prop'); });
        place(Q2.crates(x + 2), x + 3, z + 3); circ(x + 3, z + 3, 1.4, 'prop');
        ctx.placeLoose(Q2.campfire(), x, z); circ(x, z, 0.9, 'prop');
        break;
      }
      case 'ruinedVillage': {
        ring(7, 18, (hx, hz, a) => { place(Q2.cabin({ ruined: true }), hx, hz, -a, -0.1); box(hx, hz, 2.6, 2.2, -a, 'ruin'); });
        place(Q2.cart({ broken: true }), x + 4, z + 2, 0.6);
        add('stele', x - 3, z + 4, place(Q2.stele(), x - 3, z + 4, 0.2), { lore: LORE.ashVillage, title: 'Charred Marker' });
        add('chest', x + 2, z - 10, ctx.placeLoose(Q2.chest(), x + 2, z - 10, 0.4), { gold: 180, items: [['hpPotion', 3], ['relic', 1]] });
        break;
      }
      case 'ruins': case 'fortress': {
        const big = s.kind === 'fortress', R = big ? 34 : 20;
        ring(big ? 12 : 8, R, (hx, hz, a, i) => { if (i % 3 === 1) return; place(Q2.ruinWall(big ? 14 : 9, { h: big ? 6 : 3.5, seed: i, mat: s.id === 'kelan' ? Q.sand : Q.grey }), hx, hz, -a + Math.PI / 2, -0.3); box(hx, hz, big ? 7 : 4.5, 0.7, -a + Math.PI / 2, 'ruin'); });
        ring(big ? 8 : 6, R * 0.55, (hx, hz) => { place(Q2.ruinColumn({ h: 6, mat: s.id === 'kelan' ? Q.sand : Q.white }), hx, hz); circ(hx, hz, 0.8, 'ruin'); });
        if (big) for (const [dx, dz] of [[-R, -R], [R, -R], [-R, R], [R, R]]) { place(P.watchTower(ctx.PM, ctx.M, { h: 7, s: 6 }), x + dx * 0.72, z + dz * 0.72, 0.2, -2); box(x + dx * 0.72, z + dz * 0.72, 3, 3, 0.2, 'ruin'); }
        else { place(Q2.obelisk({ h: 9, mat: s.id === 'kelan' ? Q.sand : Q.white }), x, z + 4); box(x, z + 4, 1.5, 1.5, 0, 'ruin'); }
        add('stele', x + 5, z - 6, place(Q2.stele(), x + 5, z - 6, 0.5), { lore: LORE[s.id], title: s.name });
        add('chest', x - 6, z - 4, ctx.placeLoose(Q2.chest(), x - 6, z - 4, 1), { gold: 150 + Math.round(Math.abs(x) / 4), items: [['relic', 1], ['jadeShard', 1]] });
        break;
      }
      case 'mine': {
        const mx = x + 18, mz = z - 10;
        const hill = new THREE.Mesh(new THREE.SphereGeometry(16, 12, 8, 0, Math.PI * 2, 0, Math.PI / 2), Q.rockDark); hill.scale.set(1.3, 0.75, 1); hill.position.set(mx + 6, H(mx, mz) - 1, mz - 8); hill.castShadow = hill.receiveShadow = true; ctx.statics.add(hill); circ(mx + 6, mz - 8, 15, 'rock');
        place(Q2.caveMouth({}), mx, mz + 6, 0.2); circ(mx, mz + 5, 2.2, 'rock');
        place(Q2.cart(), mx - 4, mz + 10, 0.4); box(mx - 4, mz + 10, 1.4, 1, 0.4, 'prop');
        ring(3, 8, (hx, hz, a) => { place(Q2.tent({}), hx, hz, -a); box(hx, hz, 1.6, 2, -a, 'prop'); });
        for (let i = 0; i < 6; i++) { const ox = x + (r() - 0.5) * 50, oz = z + (r() - 0.5) * 50; add('ore', ox, oz, ctx.placeLoose(Q2.oreNode(), ox, oz, r() * 3)); circ(ox, oz, 0.9, 'rock'); }
        ctx.label(mx, mz + 16, 'Copper Mine');
        break;
      }
      case 'inn': {
        place(Q2.gabledHouse({ w: 16, d: 10, h: 4.5, floors: 2, roof: 'terracotta', seed: 9 }), x, z - 6, 0); box(x, z - 6, 8.3, 5.3, 0, 'building');
        place(Q2.fence(18), x + 18, z + 4, Math.PI / 2); place(Q2.fence(14), x + 11, z + 13);
        for (let i = 0; i < 3; i++) { place(Q2.benchTable(), x - 8 + i * 6, z + 6); box(x - 8 + i * 6, z + 6, 1.1, 0.9, 0, 'prop'); }
        place(Q2.cart(), x + 14, z + 6, 1.2); box(x + 14, z + 6, 1.4, 1, 1.2, 'prop');
        break;
      }
      case 'fishing': {
        ring(4, 12, (hx, hz, a, i) => { if (i === 0) return; place(Q2.cabin({ w: 4, d: 3.5 }), hx, hz, -a + Math.PI / 2); box(hx, hz, 2.2, 2, -a + Math.PI / 2, 'building'); });
        const lake = LAKES.find((l) => l.id === 'willowLake');
        if (lake) { const a = Math.atan2(lake.z - z, lake.x - x); const px = lake.x - Math.cos(a) * (lake.r + 2), pz = lake.z - Math.sin(a) * (lake.r + 2); const pr = Q2.pier(12); place(pr, px, pz, Math.PI / 2 - a, 0.2); ctx.deck({ x: px + Math.cos(a) * 6, z: pz + Math.sin(a) * 6, hx: 1.1, hz: 6.2, yaw: Math.PI / 2 - a, y0: hf.ground(px, pz) + 0.75, y1: hf.ground(px, pz) + 0.75 });
          for (let i = 0; i < 2; i++) { const bx = lake.x - Math.cos(a + 0.4 * (i ? 1 : -1)) * (lake.r - 6), bz = lake.z - Math.sin(a + 0.4 * (i ? 1 : -1)) * (lake.r - 6); const b = Q2.boat(); b.position.set(bx, hf.waterAt(bx, bz) - 0.1, bz); b.rotation.y = a; ctx.statics.add(b); } }
        break;
      }
      case 'citadel': {
        place(Q2.ziggurat({ base: 34, tiers: 4, mat: Q.white }), x + 30, z, -Math.PI / 2); box(x + 30, z, 17, 17, 0, 'temple');
        ring(10, 46, (hx, hz) => { place(Q2.ruinColumn({ h: 11, broken: r() < 0.4, mat: Q.marble }), hx, hz); circ(hx, hz, 0.8, 'ruin'); });
        for (const dz of [-24, 24]) { place(Q2.obelisk({ h: 16, mat: Q.marble }), x - 20, z + dz); box(x - 20, z + dz, 1.5, 1.5, 0, 'ruin'); }
        add('stele', x - 30, z + 8, place(Q2.stele(), x - 30, z + 8, -Math.PI / 2), { lore: LORE.sunfall, title: 'Sun Tablet' });
        add('chest', x + 8, z - 30, ctx.placeLoose(Q2.chest(), x + 8, z - 30, 0), { gold: 1200, items: [['sunShard', 2], ['relic', 2]] });
        break;
      }
    }
    if (s.rest) { const fx = x + (s.kind === 'inn' ? 0 : 3), fz = z + (s.kind === 'inn' ? 12 : 2); add('campfire', fx, fz, ctx.placeLoose(Q2.campfire(), fx, fz)); circ(fx, fz, 0.9, 'prop'); }
  };
  for (const s of SETTLEMENTS) settlement(s);

  // ---- hidden places
  const moon = ZONES.find((z) => z.id === 'moonwell');
  ctx.placeLoose(P.well(ctx.PM, ctx.M), moon.x, moon.z + 10); circ(moon.x, moon.z + 10, 1.4, 'prop');
  add('stele', moon.x + 6, moon.z - 4, place(Q2.stele(), moon.x + 6, moon.z - 4, -0.6), { lore: LORE.moonwell, title: 'Moonwell Stone' });
  add('chest', moon.x - 8, moon.z + 4, ctx.placeLoose(Q2.chest(), moon.x - 8, moon.z + 4, 0.8), { gold: 400, items: [['relic', 1], ['jadeShard', 2]] });
  ring2(moon.x, moon.z, 9, 16, (x, z) => { place(Q2.ruinColumn({ h: 5, mat: Q.marble }), x, z); circ(x, z, 0.8, 'ruin'); });
  const hol = ZONES.find((z) => z.id === 'hollow');
  place(Q2.cabin({ w: 5, d: 4 }), hol.x, hol.z, 0.4, -0.2); box(hol.x, hol.z, 2.6, 2.2, 0.4, 'building');
  add('chest', hol.x + 5, hol.z + 3, ctx.placeLoose(Q2.chest(), hol.x + 5, hol.z + 3, 2), { gold: 900, items: [['relic', 2], ['mireEssence', 3]] });
  add('stele', hol.x - 4, hol.z + 5, place(Q2.stele(), hol.x - 4, hol.z + 5, 0.9), { lore: LORE.hollow, title: "Hermit's Journal" });
  const falls = ctx.waterfall;
  if (falls) add('stele', falls.x + 14, falls.z + 10, place(Q2.stele(), falls.x + 14, falls.z + 10, -0.8), { lore: LORE.falls, title: 'Hunters’ Marker' });

  // ---- rest points along the Caravan Road and signposts at junctions
  const main = ROADS.find((r) => r.main);
  for (let i = 1; i < main.pts.length - 1; i += 2) {
    const [x, z] = main.pts[i], [nx, nz] = main.pts[i + 1];
    const a = Math.atan2(nz - z, nx - x), ox = x - Math.sin(a) * 9, oz = z + Math.cos(a) * 9;
    if (ctx.blocked(ox, oz, 4)) continue;
    add('campfire', ox, oz, ctx.placeLoose(Q2.campfire(), ox, oz)); circ(ox, oz, 0.9, 'prop');
    place(Q2.benchTable(), ox + 3, oz + 2, a); box(ox + 3, oz + 2, 1.1, 0.9, a, 'prop');
  }
  for (const road of ROADS) {
    if (road.main) continue;
    const [x, z] = road.pts[0], [nx, nz] = road.pts[1];
    const a = Math.atan2(nx - x, nz - z);
    const sx = x + Math.cos(a) * 5, sz = z - Math.sin(a) * 5;
    if (ctx.blocked(sx, sz, 1) && !ctx.inCity(sx, sz)) continue;
    const target = ZONES.find((zn) => Math.hypot(zn.x - road.pts[road.pts.length - 1][0], zn.z - road.pts[road.pts.length - 1][1]) < zn.r) || null;
    place(Q2.signpost([{ text: target ? target.name : road.name, yaw: -a + Math.PI / 2 }, { text: 'Caravan Road', yaw: Math.PI }]), sx, sz); circ(sx, sz, 0.3, 'post');
  }
  // ---- wreckage and roadside clutter
  const rr = mulberry32(777);
  for (const road of ROADS) for (let i = 0; i < road.pts.length - 1; i++) {
    if (rr() > 0.45) continue;
    const [x0, z0] = road.pts[i], [x1, z1] = road.pts[i + 1], t = 0.3 + rr() * 0.4;
    const x = x0 + (x1 - x0) * t + (rr() - 0.5) * 16, z = z0 + (z1 - z0) * t + (rr() - 0.5) * 16;
    if (ctx.blocked(x, z, 3) || hf.waterAt(x, z) > hf.ground(x, z) - 0.5) continue;
    const pick = rr();
    if (pick < 0.4) { place(Q2.cart({ broken: true }), x, z, rr() * 6); box(x, z, 1.4, 1, 0, 'prop'); }
    else if (pick < 0.7) { place(Q2.crates(Math.round(x)), x, z); circ(x, z, 1.4, 'prop'); }
    else { place(Q2.statue({ style: x > 1000 ? 'western' : 'eastern', h: 3, mat: Q.grey }), x, z, rr() * 6, -0.6); box(x, z, 1.3, 1.3, 0, 'ruin'); }
  }

  // ---- gathering nodes, fishing spots
  const gr = mulberry32(4041);
  let herbs = 0, ores = 0;
  for (let i = 0; i < 9000 && (herbs < 120 || ores < 85); i++) {
    const zn = ZONES[Math.floor(gr() * ZONES.length)];
    const a = gr() * Math.PI * 2, d = Math.sqrt(gr()) * zn.r, x = zn.x + Math.cos(a) * d, z = zn.z + Math.sin(a) * d;
    if (ctx.blocked(x, z, 2) || hf.waterAt(x, z) > hf.ground(x, z) - 0.3 || hf.normal(x, z).y < 0.85) continue;
    const st = dominantStyle(x, z);
    if (herbs < 120 && ['meadow', 'forest', 'swamp', 'darkforest', 'steppe', 'farmland', 'jungle', 'coast'].includes(st)) { add('herb', x, z, ctx.placeLoose(Q2.herbNode(), x, z, gr() * 6)); herbs++; }
    else if (ores < 85 && ['mountain', 'canyon', 'ravine', 'snow', 'volcanic', 'ruins', 'desert'].includes(st)) { add('ore', x, z, ctx.placeLoose(Q2.oreNode(), x, z, gr() * 6)); circ(x, z, 0.9, 'rock'); ores++; }
  }
  for (const rv of RIVER_DATA) {
    if (rv.width < 10) continue;
    for (let i = 4; i < rv.pts.length - 4; i += 9) {
      const [x, z] = rv.pts[i], [x2, z2] = rv.pts[i + 1], L = Math.hypot(x2 - x, z2 - z), nx = -(z2 - z) / L, nz = (x2 - x) / L;
      const fx = x + nx * (rv.width / 2 + 2.5), fz = z + nz * (rv.width / 2 + 2.5);
      if (!hf.inBounds(fx, fz, 120) || ctx.blocked(fx, fz, 2)) continue;
      add('fish', fx, fz, makeFishSpot(fx, hf.waterAt(x, z), fz, ctx.scene), { water: { x, z } });
    }
  }
  for (const l of LAKES) if (l.r > 20) for (let k = 0; k < 3; k++) { const a = k * 2.1 + 0.5, fx = l.x + Math.cos(a) * (l.r + 3), fz = l.z + Math.sin(a) * (l.r + 3); add('fish', fx, fz, makeFishSpot(fx, hf.waterAt(l.x, l.z), fz, ctx.scene), { water: { x: l.x, z: l.z } }); }

  // ---- rocks by terrain style (one instanced field)
  const rocks = [];
  for (let i = 0; i < 12000; i++) {
    const x = ctx.bounds.x0 + rnd() * (ctx.bounds.x1 - ctx.bounds.x0), z = ctx.bounds.z0 + rnd() * (ctx.bounds.z1 - ctx.bounds.z0);
    if (ctx.blocked(x, z, 2)) continue;
    const st = dominantStyle(x, z), y = hf.ground(x, z);
    const p = { mountain: 0.5, snow: 0.3, canyon: 0.45, ravine: 0.4, volcanic: 0.4, desert: 0.08, ruins: 0.2, steppe: 0.05, darkforest: 0.08, coast: 0.08, island: 0.1 }[st] || 0.03;
    if (rnd() > p || hf.waterAt(x, z) > y - 0.2) continue;
    const big = st === 'mountain' || st === 'canyon' || st === 'ravine' || st === 'snow' ? 3 : 1.2;
    const s = 0.5 + rnd() * big;
    rocks.push([x, y, z, s]);
    if (s > 1) circ(x, z, s * 0.75, 'rock');
  }
  ctx.scene.add(P.rockField(ctx.PM, rocks, { seed: 17 }));
}

function ring2(x, z, n, rad, fn) { for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2; fn(x + Math.cos(a) * rad, z + Math.sin(a) * rad); } }

function makeFishSpot(x, y, z, scene) {
  const g = new THREE.Group();
  const ring = new THREE.Mesh(new THREE.RingGeometry(0.4, 0.55, 20), new THREE.MeshBasicMaterial({ color: '#cfefff', transparent: true, opacity: 0.6, depthWrite: false }));
  ring.rotation.x = -Math.PI / 2; g.add(ring);
  g.position.set(x, y + 0.05, z);
  g.userData.update = (t) => { const k = (t * 0.6) % 1; ring.scale.setScalar(1 + k * 2.5); ring.material.opacity = 0.6 * (1 - k); };
  g.userData.noBatch = true;
  scene.add(g);
  return g;
}

/** Nearest point on any wide river: { x, z, d, nx, nz (unit normal pointing to the query), w } */
export function nearestRiverPoint(x, z) {
  let best = null;
  for (const r of RIVER_DATA) {
    if (r.width < 10) continue;
    for (const [px, pz] of r.pts) {
      const d = Math.hypot(x - px, z - pz);
      if (!best || d < best.d) best = { x: px, z: pz, d, nx: (x - px) / (d || 1), nz: (z - pz) / (d || 1), w: r.width };
    }
  }
  return best;
}
