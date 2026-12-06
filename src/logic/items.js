// Items, equipment and inventory rules. Pure data + functions (no DOM/THREE),
// shared with the Phase 5 server.
export const INV_SIZE = 30;
export const STACK = 50;
export const SLOTS = ['weapon', 'shield', 'chest', 'feet', 'ring'];
export const SLOT_NAMES = { weapon: 'Weapon', shield: 'Shield', chest: 'Chest', feet: 'Feet', ring: 'Ring' };
export const RARITY = { common: '#d8cfbf', fine: '#7fd38a', rare: '#6fb6ff', epic: '#c78bff' };

export const ITEMS = {
  hpPotion: { name: 'Herbal Draught', kind: 'consumable', icon: '🧪', desc: 'Restores 35% HP.', heal: { hp: 0.35 }, cooldown: 1.5, value: 12, price: 30 },
  mpPotion: { name: 'Lotus Tea', kind: 'consumable', icon: '🍵', desc: 'Restores 35% MP.', heal: { mp: 0.35 }, cooldown: 1.5, value: 12, price: 30 },
  jackalPelt: { name: 'Jackal Pelt', kind: 'material', icon: '🦊', desc: 'Sold to tanners.', value: 8 },
  stinger: { name: 'Scorpion Stinger', kind: 'material', icon: '🦂', desc: 'Prized by apothecaries.', value: 22 },
  carapace: { name: 'Chitin Plate', kind: 'material', icon: '🛡', desc: 'Hard as lacquer.', value: 16 },
  boarHide: { name: 'Boar Hide', kind: 'material', icon: '🐗', desc: 'Thick, bristly leather.', value: 9 },
  tusk: { name: 'Boar Tusk', kind: 'material', icon: '🦷', desc: 'Carved into charms.', value: 18 },
  oldTusk: { name: "Old Tusk's Ivory", kind: 'trophy', icon: '✨', desc: 'Trophy of a legendary boar.', value: 250 },
  jadeShard: { name: 'Jade Shard', kind: 'material', icon: '💠', desc: 'Rare gemstone fragment. Sells well.', value: 60 },
};

// ------------------------------------------------------------------ equipment tables
const TIERS = [
  { t: 1, level: 1, rarity: 'common', mul: 1 },
  { t: 2, level: 8, rarity: 'fine', mul: 2.4 },
  { t: 3, level: 20, rarity: 'rare', mul: 5 },
  { t: 4, level: 35, rarity: 'epic', mul: 8.5 },
];
const NAMES = {
  eastern: { weapon: ['Recruit Jian', 'Bronze Jian', 'Jade-Tassel Jian', 'Dragonbone Jian'], chest: ['Padded Tunic', 'Ox-Hide Lamellar', 'Crimson Lamellar Cuirass', 'Golden Scale Armour'], icon: '🗡', chestIcon: '🥋' },
  western: { weapon: ['Iron Longsword', 'Steel Longsword', 'Greyfell Longsword', 'Sunforged Blade'], chest: ['Quilted Gambeson', 'Chainmail Hauberk', 'Tempered Plate Cuirass', 'Lionheart Plate'], icon: '⚔', chestIcon: '🦺' },
  archer: { weapon: ['Hunting Bow', 'Horn Bow', 'Willow Recurve Bow', 'Phoenix Bow'], chest: ['Wind Robe', 'Hardened Leather Vest', 'Jade Wind Robe', 'Skyweaver Mantle'], icon: '🏹', chestIcon: '🧥' },
};
const SHIELDS = ['Wicker Shield', 'Bronze-Rimmed Shield', 'Cloudspiral Shield', 'Lion Kite Shield'];
const BOOTS = ['Cloth Shoes', 'Trail Boots', 'Black Ox Boots', 'Steel Sabatons'];
const RINGS = ['Copper Ring', 'Jade Ring', 'Ruby Signet', 'Phoenix Seal'];

for (const tier of TIERS) {
  const { t, level, rarity, mul } = tier;
  for (const [cls, n] of Object.entries(NAMES)) {
    ITEMS[`${cls}_weapon_${t}`] = { name: n.weapon[t - 1], kind: 'equip', slot: 'weapon', cls: [cls], level, rarity, icon: n.icon, stats: { atk: Math.round(9 * mul) }, value: Math.round(20 * mul * mul), price: Math.round(60 * mul * mul) };
    ITEMS[`${cls}_chest_${t}`] = { name: n.chest[t - 1], kind: 'equip', slot: 'chest', cls: [cls], level, rarity, icon: n.chestIcon, stats: { def: Math.round((cls === 'archer' ? 5 : 7) * mul), hp: Math.round(25 * mul) }, value: Math.round(18 * mul * mul), price: Math.round(55 * mul * mul) };
  }
  ITEMS[`shield_${t}`] = { name: SHIELDS[t - 1], kind: 'equip', slot: 'shield', cls: ['eastern', 'western'], level, rarity, icon: '🛡', stats: { def: Math.round(5 * mul), hp: Math.round(10 * mul) }, value: Math.round(15 * mul * mul), price: Math.round(45 * mul * mul) };
  ITEMS[`boots_${t}`] = { name: BOOTS[t - 1], kind: 'equip', slot: 'feet', level, rarity, icon: '🥾', stats: { def: Math.round(2 * mul), speed: t >= 3 ? 0.05 : 0 }, value: Math.round(10 * mul * mul), price: Math.round(30 * mul * mul) };
  ITEMS[`ring_${t}`] = { name: RINGS[t - 1], kind: 'equip', slot: 'ring', level, rarity, icon: '💍', stats: { crit: 0.01 * t, mp: Math.round(15 * mul) }, value: Math.round(25 * mul * mul), price: Math.round(80 * mul * mul) };
}

export function item(k) { return ITEMS[k]; }
export function canUseClass(it, archetype) { return !it.cls || it.cls.includes(archetype); }

/** Human-readable stat lines for tooltips. */
export function statLines(it) {
  const s = it.stats || {}, out = [];
  if (s.atk) out.push(`Attack +${s.atk}`);
  if (s.def) out.push(`Defence +${s.def}`);
  if (s.hp) out.push(`Max HP +${s.hp}`);
  if (s.mp) out.push(`Max MP +${s.mp}`);
  if (s.crit) out.push(`Critical +${Math.round(s.crit * 100)}%`);
  if (s.speed) out.push(`Move speed +${Math.round(s.speed * 100)}%`);
  return out;
}

/** Sum of equipment bonuses. */
export function equipBonus(equip = {}) {
  const b = { atk: 0, def: 0, hp: 0, mp: 0, crit: 0, speed: 0 };
  for (const k of Object.values(equip)) {
    const it = k && ITEMS[k]; if (!it?.stats) continue;
    for (const [s, v] of Object.entries(it.stats)) b[s] += v;
  }
  return b;
}

/** Best starting gear for a character's class and level (used for new and migrated characters). */
export function defaultEquipment(archetype, level) {
  const tier = [...TIERS].reverse().find((t) => t.level <= level) || TIERS[0];
  const eq = { weapon: `${archetype}_weapon_${tier.t}`, chest: `${archetype}_chest_${tier.t}`, feet: `boots_${tier.t}` };
  if (archetype !== 'archer') eq.shield = `shield_${tier.t}`;
  if (level >= 15) eq.ring = `ring_${Math.min(tier.t, 3)}`;
  return eq;
}

// ------------------------------------------------------------------ inventory (array of {k, n} | null)
export function ensureInventory(char) {
  if (!Array.isArray(char.inv)) {
    char.inv = new Array(INV_SIZE).fill(null);
    // migrate the Phase 2 bag object
    for (const [k, n] of Object.entries(char.bag || { hpPotion: 5, mpPotion: 5 })) if (ITEMS[k] && n > 0) addItem(char, k, n);
    delete char.bag;
  }
  while (char.inv.length < INV_SIZE) char.inv.push(null);
  if (!char.equip) char.equip = defaultEquipment(char.archetype, char.level || 1);
  char.gold = char.gold || 0;
  return char;
}

export function countItem(char, k) { return char.inv.reduce((s, e) => s + (e && e.k === k ? e.n : 0), 0); }

/** Adds items; returns how many did not fit. */
export function addItem(char, k, n = 1) {
  const it = ITEMS[k]; if (!it) return n;
  const max = it.kind === 'equip' ? 1 : STACK;
  for (const e of char.inv) if (n > 0 && e && e.k === k && e.n < max) { const a = Math.min(n, max - e.n); e.n += a; n -= a; }
  for (let i = 0; i < char.inv.length && n > 0; i++) if (!char.inv[i]) { const a = Math.min(n, max); char.inv[i] = { k, n: a }; n -= a; }
  return n;
}

export function removeItem(char, k, n = 1) {
  if (countItem(char, k) < n) return false;
  for (let i = char.inv.length - 1; i >= 0 && n > 0; i--) {
    const e = char.inv[i]; if (!e || e.k !== k) continue;
    const a = Math.min(n, e.n); e.n -= a; n -= a; if (!e.n) char.inv[i] = null;
  }
  return true;
}

export function freeSlots(char) { return char.inv.filter((e) => !e).length; }

/** Equip from an inventory slot; the replaced piece goes back into that slot. */
export function equipFromSlot(char, idx) {
  const e = char.inv[idx], it = e && ITEMS[e.k];
  if (!it || it.kind !== 'equip') return { ok: false, msg: 'That cannot be equipped.' };
  if (!canUseClass(it, char.archetype)) return { ok: false, msg: 'Your class cannot use this.' };
  if ((char.level || 1) < it.level) return { ok: false, msg: `Requires level ${it.level}.` };
  const prev = char.equip[it.slot];
  char.equip[it.slot] = e.k;
  char.inv[idx] = prev ? { k: prev, n: 1 } : null;
  return { ok: true, msg: `Equipped ${it.name}.` };
}

export function unequip(char, slot) {
  const k = char.equip[slot]; if (!k) return { ok: false, msg: '' };
  if (!freeSlots(char)) return { ok: false, msg: 'Your bag is full.' };
  delete char.equip[slot];
  addItem(char, k, 1);
  return { ok: true, msg: `Unequipped ${ITEMS[k].name}.` };
}

export function sellValue(k) { return ITEMS[k]?.value || 1; }
