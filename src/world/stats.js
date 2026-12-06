// Derived character stats. Phase 1 only reads them (no combat yet), but the
// formulas live here so later phases (combat, levelling) share one source.
import { ARCHETYPES } from '../characters.js';
import { MAX_LEVEL, expToNext } from '../logic/combat.js';
import { equipBonus } from '../logic/items.js';

export { MAX_LEVEL, expToNext };

/** @param buffs multipliers from active skill buffs, e.g. { def: 0.2, atk: 0.1, crit: 0.05 } */
export function deriveStats(c, buffs = {}) {
  const eq = equipBonus(c.equip);
  const a = ARCHETYPES[c.archetype];
  const L = Math.max(1, Math.min(MAX_LEVEL, c.level || 1));
  const grow = L - 1;
  const STR = a.stats.STR + grow, INT = a.stats.INT + grow;
  const DEX = a.stats.DEX + Math.floor(grow * 0.5), VIT = a.stats.VIT + Math.floor(grow * 0.5);
  const maxHP = 80 + VIT * 12 + L * 22 + eq.hp;
  const maxMP = 40 + INT * 10 + L * 12 + eq.mp;
  return {
    level: L, STR, INT, DEX, VIT, maxHP, maxMP,
    hp: Math.min(c.hp ?? maxHP, maxHP), mp: Math.min(c.mp ?? maxMP, maxMP),
    exp: c.exp || 0, expNext: expToNext(L),
    hit: Math.round(DEX * 2 + L), parry: Math.round(DEX * 1.5 + L),
    critChance: Math.min(0.5, 0.05 + DEX * 0.002 + eq.crit + (buffs.crit || 0)),
    atk: Math.round(((c.archetype === 'archer' ? DEX * 1.4 + STR * 0.9 : STR * 2.2) + L * 3 + eq.atk) * (1 + (buffs.atk || 0))),
    def: Math.round((VIT * 1.6 + L * 2 + eq.def) * (1 + (buffs.def || 0))),
    speedBonus: eq.speed, equipAtk: eq.atk, equipDef: eq.def,
  };
}
