import { LEVEL_CAP } from './config.js';
// Pure game rules: no DOM, no THREE. (Item tables live in items.js, skills in skills.js.) The same module is meant to run on the
// authoritative server in Phase 5, so every random roll takes an rng argument.
import { MONSTERS } from './bestiary.js';
export { MONSTERS };

export function monsterStats(key, level) {
  const d = MONSTERS[key], L = level - 1;
  if (d.curve) { // shared 1–60 curve × species multipliers
    const k = d.curve;
    return {
      level, maxHp: Math.round((60 + 22 * L + 0.25 * L * L) * (k.hp || 1)), atk: Math.round((10 + 4 * L + 0.07 * L * L) * (k.atk || 1)),
      def: Math.round((4 + 1.3 * L) * (k.def || 1)), hit: 10 + level * 3, parry: 6 + level * 2,
    };
  }
  return {
    level, maxHp: Math.round(d.hp + d.hpPerLv * L), atk: Math.round(d.atk + d.atkPerLv * L),
    def: Math.round(d.def + d.defPerLv * L), hit: 10 + level * 3, parry: 6 + level * 2,
  };
}

export const ATTACK_RANGE = { eastern: 2.3, western: 2.3, archer: 16 };

/**
 * Resolve one hit. att = { atk, hit, level, critChance }, def = { def, parry, level }.
 * Returns { miss, crit, amount }.
 */
export function rollDamage(att, def, rng, mult = 1) {
  const lvDiff = (att.level || 1) - (def.level || 1);
  const hitChance = clamp(0.88 + (att.hit - def.parry) * 0.004 + lvDiff * 0.01, 0.55, 0.99);
  if (rng() > hitChance) return { miss: true, crit: false, amount: 0 };
  const crit = rng() < (att.critChance ?? 0.08);
  const raw = att.atk * mult * (0.9 + rng() * 0.2);
  const mitigated = raw * (100 / (100 + def.def * 1.6)) * (1 + clamp(lvDiff, -10, 10) * 0.02);
  return { miss: false, crit, amount: Math.max(1, Math.round(mitigated * (crit ? 1.75 : 1))) };
}

/** Experience for a kill, scaled by level difference (grey mobs give almost nothing). */
export function expForKill(base, monLevel, playerLevel) {
  const diff = monLevel - playerLevel;
  const f = diff >= 0 ? 1 + Math.min(diff, 8) * 0.1 : Math.max(0.02, 1 + diff * 0.15);
  return Math.max(1, Math.round(base * f * (1 + monLevel * 0.08)));
}

export function rollLoot(key, rng) {
  const d = MONSTERS[key];
  const gold = Math.round(d.gold[0] + rng() * (d.gold[1] - d.gold[0]));
  const items = {};
  for (const [item, chance] of d.drops) if (rng() < chance) items[item] = (items[item] || 0) + 1;
  return { gold, items };
}

export const MAX_LEVEL = LEVEL_CAP;
export const expToNext = (level) => Math.round(100 * Math.pow(level, 1.85));

/** Add EXP to a character record; returns the number of levels gained. */
export function grantExp(char, amount) {
  char.level = char.level || 1; char.exp = (char.exp || 0) + amount;
  let gained = 0;
  while (char.level < MAX_LEVEL && char.exp >= expToNext(char.level)) { char.exp -= expToNext(char.level); char.level++; gained++; }
  if (char.level >= MAX_LEVEL) char.exp = 0;
  return gained;
}

/** Death penalty: lose 3% of the current level's requirement (never de-levels). */
export function deathPenalty(char) {
  const loss = Math.round(expToNext(char.level || 1) * 0.03);
  const lost = Math.min(char.exp || 0, loss);
  char.exp = (char.exp || 0) - lost;
  return lost;
}

export function mulberry(seed) {
  let a = seed >>> 0;
  return () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
