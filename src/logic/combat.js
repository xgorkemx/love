// Pure game rules: no DOM, no THREE. The same module is meant to run on the
// authoritative server in Phase 5, so every random roll takes an rng argument.
export const ITEMS = {
  hpPotion: { name: 'Herbal Draught', kind: 'consumable', icon: '🧪', desc: 'Restores 35% HP.', heal: { hp: 0.35 }, cooldown: 1.5, value: 12 },
  mpPotion: { name: 'Lotus Tea', kind: 'consumable', icon: '🍵', desc: 'Restores 35% MP.', heal: { mp: 0.35 }, cooldown: 1.5, value: 12 },
  jackalPelt: { name: 'Jackal Pelt', kind: 'material', icon: '🦊', desc: 'Sold to tanners.', value: 8 },
  stinger: { name: 'Scorpion Stinger', kind: 'material', icon: '🦂', desc: 'Prized by apothecaries.', value: 22 },
  carapace: { name: 'Chitin Plate', kind: 'material', icon: '🛡', desc: 'Hard as lacquer.', value: 16 },
  boarHide: { name: 'Boar Hide', kind: 'material', icon: '🐗', desc: 'Thick, bristly leather.', value: 9 },
  tusk: { name: 'Boar Tusk', kind: 'material', icon: '🦷', desc: 'Carved into charms.', value: 18 },
  oldTusk: { name: "Old Tusk's Ivory", kind: 'trophy', icon: '✨', desc: 'Trophy of a legendary boar.', value: 250 },
  jadeShard: { name: 'Jade Shard', kind: 'material', icon: '💠', desc: 'Rare. Used for enhancement (Phase 3).', value: 60 },
};

/** Monster templates. hp/atk/def scale with level. */
export const MONSTERS = {
  jackal: {
    name: 'Sand Jackal', model: 'jackal', levels: [3, 6], aggressive: true, aggroRange: 9, leash: 34,
    hp: 70, hpPerLv: 26, atk: 9, atkPerLv: 3.2, def: 4, defPerLv: 1.6, speed: 5.2, attackRange: 1.7, attackCd: 1.6,
    exp: 26, gold: [3, 9], drops: [['jackalPelt', 0.55], ['hpPotion', 0.12], ['jadeShard', 0.02]],
  },
  scorpion: {
    name: 'Giant Scorpion', model: 'scorpion', levels: [7, 11], aggressive: true, aggroRange: 11, leash: 30,
    hp: 120, hpPerLv: 40, atk: 14, atkPerLv: 4.2, def: 9, defPerLv: 2.4, speed: 3.8, attackRange: 2.3, attackCd: 2.0,
    exp: 48, gold: [8, 20], drops: [['stinger', 0.45], ['carapace', 0.35], ['mpPotion', 0.15], ['jadeShard', 0.04]],
  },
  boar: {
    name: 'Steppe Boar', model: 'boar', levels: [1, 4], aggressive: false, aggroRange: 0, leash: 32,
    hp: 60, hpPerLv: 22, atk: 7, atkPerLv: 2.8, def: 5, defPerLv: 1.4, speed: 4.6, attackRange: 1.9, attackCd: 1.8,
    exp: 20, gold: [2, 7], drops: [['boarHide', 0.5], ['tusk', 0.25], ['hpPotion', 0.15]],
  },
  oldTusk: {
    name: 'Old Tusk', title: 'Elite', model: 'boar', elite: true, levels: [12, 12], aggressive: false, aggroRange: 0, leash: 45,
    hp: 900, hpPerLv: 120, atk: 30, atkPerLv: 5, def: 22, defPerLv: 3, speed: 5.0, attackRange: 2.8, attackCd: 2.2,
    exp: 900, gold: [120, 220], drops: [['oldTusk', 1], ['tusk', 1], ['jadeShard', 0.6], ['hpPotion', 1]], respawn: 180,
  },
};

export function monsterStats(key, level) {
  const d = MONSTERS[key], L = level - 1;
  return {
    level, maxHp: Math.round(d.hp + d.hpPerLv * L), atk: Math.round(d.atk + d.atkPerLv * L),
    def: Math.round(d.def + d.defPerLv * L), hit: 10 + level * 3, parry: 6 + level * 2,
  };
}

/** Class skill (one per archetype in Phase 2; the full skill tree is Phase 3). */
export const SKILLS = {
  eastern: { key: 'risingDragon', name: 'Rising Dragon Cut', icon: '🐉', mp: 40, cooldown: 6, mult: 2.1, range: 2.6, desc: 'A leaping two-handed cut for 210% damage.' },
  western: { key: 'shieldBash', name: 'Shield Bash', icon: '🛡', mp: 35, cooldown: 8, mult: 1.6, range: 2.4, stun: 2, desc: '160% damage and stuns for 2 s.' },
  archer: { key: 'piercingShot', name: 'Piercing Shot', icon: '➶', mp: 40, cooldown: 6, mult: 2.3, range: 18, desc: 'A charged arrow for 230% damage.' },
};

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

export const MAX_LEVEL = 100;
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
