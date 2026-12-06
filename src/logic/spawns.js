// Spawn table + respawn scheduling (pure; meant to run on the authoritative
// server in Phase 5). Every monster belongs to exactly one spawn slot; a slot is
// either alive or waiting to respawn, so a slot can never hold two monsters.
import { ZONES } from './zones.js';
import { MONSTERS } from './bestiary.js';
import { RESPAWN_SECONDS } from './config.js';
import { mulberry } from './combat.js';

/**
 * Build all spawn slots. `ok(x, z)` is the walkability test supplied by the host
 * (terrain, water, slope, buildings). Deterministic for a given seed.
 */
export function buildSpawnTable(ok, seed = 9001) {
  const rng = mulberry(seed), slots = [];
  let id = 1;
  const pickSpecies = (zone) => {
    let r = rng() * zone.species.reduce((s, [, w]) => s + w, 0);
    for (const [k, w] of zone.species) { if ((r -= w) <= 0) return k; }
    return zone.species[zone.species.length - 1][0];
  };
  const level = (key) => { const [a, b] = MONSTERS[key].levels; return a + Math.floor(rng() * (b - a + 1)); };
  for (const zone of ZONES) {
    let placed = 0, guard = 0;
    while (placed < zone.count && guard++ < 4000) {
      // packs of 2–4 of one species around a random point in the inner 85 % of the zone
      const a = rng() * Math.PI * 2, d = Math.sqrt(rng()) * zone.r * 0.85;
      const cx = zone.x + Math.cos(a) * d, cz = zone.z + Math.sin(a) * d;
      if (!ok(cx, cz)) continue;
      const key = pickSpecies(zone), n = 2 + Math.floor(rng() * 3);
      for (let i = 0; i < n && placed < zone.count; i++) {
        const x = cx + (rng() - 0.5) * 10, z = cz + (rng() - 0.5) * 10;
        if (!ok(x, z) || Math.hypot(x - zone.x, z - zone.z) > zone.r) continue;
        slots.push({ id: id++, zone: zone.id, key, level: level(key), x, z });
        placed++;
      }
    }
    for (const [key, x, z] of zone.uniques || []) slots.push({ id: id++, zone: zone.id, key, level: level(key), x, z, unique: true });
  }
  return slots;
}

/** Level information per zone, derived from the real spawn slots (used by the map). */
export function zoneLevelInfo(slots) {
  const info = {};
  for (const zone of ZONES) info[zone.id] = { min: Infinity, max: -Infinity, species: new Map(), elites: [] };
  for (const s of slots) {
    const z = info[s.zone], def = MONSTERS[s.key];
    if (def.elite) { if (!z.elites.some((e) => e.key === s.key)) z.elites.push({ key: s.key, name: def.name, title: def.title, level: s.level }); continue; }
    z.min = Math.min(z.min, s.level); z.max = Math.max(z.max, s.level);
    const sp = z.species.get(s.key) || { key: s.key, name: def.name, min: Infinity, max: -Infinity, count: 0, rank: def.rank };
    sp.min = Math.min(sp.min, s.level); sp.max = Math.max(sp.max, s.level); sp.count++;
    z.species.set(s.key, sp);
  }
  for (const z of Object.values(info)) {
    z.species = [...z.species.values()];
    if (!Number.isFinite(z.min)) { // zones with only a unique monster
      const lv = z.elites.map((e) => e.level);
      z.min = lv.length ? Math.min(...lv) : 0; z.max = lv.length ? Math.max(...lv) : 0;
    }
  }
  return info;
}

/** Authoritative respawn clock for every slot. Times are in seconds of game time. */
export class SpawnDirector {
  constructor(slots, { respawn = RESPAWN_SECONDS } = {}) {
    this.respawn = respawn;
    this.slots = new Map(slots.map((s) => [s.id, { ...s, alive: true, diedAt: null, respawnAt: null, generation: 0 }]));
  }
  get(id) { return this.slots.get(id); }
  /** Mark a slot dead. Returns false (and changes nothing) if it was already dead. */
  kill(id, now) {
    const s = this.slots.get(id);
    if (!s || !s.alive) return false;
    s.alive = false; s.diedAt = now;
    s.respawnAt = now + (MONSTERS[s.key].respawn ?? this.respawn);
    return true;
  }
  /** Slots whose timer has elapsed; they become alive (one monster each). */
  due(now) {
    const out = [];
    for (const s of this.slots.values()) {
      if (!s.alive && now >= s.respawnAt) { s.alive = true; s.generation++; s.respawnAt = null; out.push(s); }
    }
    return out;
  }
  aliveCount() { let n = 0; for (const s of this.slots.values()) if (s.alive) n++; return n; }
}
