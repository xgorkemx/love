// Derived character stats. Phase 1 only reads them (no combat yet), but the
// formulas live here so later phases (combat, levelling) share one source.
import { ARCHETYPES } from '../characters.js';

export const MAX_LEVEL = 100;
export const expToNext = (level) => Math.round(100 * Math.pow(level, 1.85));

export function deriveStats(c) {
  const a = ARCHETYPES[c.archetype];
  const L = Math.max(1, Math.min(MAX_LEVEL, c.level || 1));
  const grow = L - 1;
  const STR = a.stats.STR + grow, INT = a.stats.INT + grow;
  const DEX = a.stats.DEX + Math.floor(grow * 0.5), VIT = a.stats.VIT + Math.floor(grow * 0.5);
  const maxHP = 80 + VIT * 12 + L * 22;
  const maxMP = 40 + INT * 10 + L * 12;
  return {
    level: L, STR, INT, DEX, VIT, maxHP, maxMP,
    hp: Math.min(c.hp ?? maxHP, maxHP), mp: Math.min(c.mp ?? maxMP, maxMP),
    exp: c.exp || 0, expNext: expToNext(L),
    phyAtk: Math.round(STR * 2.2 + L * 3), magAtk: Math.round(INT * 2.2 + L * 3),
    phyDef: Math.round(VIT * 1.6 + L * 2), magDef: Math.round(INT * 1.4 + L * 2),
    hit: Math.round(DEX * 2 + L), parry: Math.round(DEX * 1.5 + L),
  };
}
