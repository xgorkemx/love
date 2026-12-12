// Every monster species in the world (pure data). Stats come from one shared 1–60
// curve (logic/combat.js monsterStats) times per-species multipliers, so balance
// is consistent from the first boar to the endgame colossus.
// model: body type for the client renderer; pal: colour palette; scale: size.
const tierGear = (t, p) => [[`eastern_weapon_${t}`, p], [`western_weapon_${t}`, p], [`archer_weapon_${t}`, p], [`eastern_chest_${t}`, p], [`western_chest_${t}`, p], [`archer_chest_${t}`, p], [`shield_${t}`, p], [`boots_${t}`, p], [`ring_${t}`, p * 0.6]];
const gearFor = (lv, p = 0.012) => tierGear(lv >= 55 ? 6 : lv >= 45 ? 5 : lv >= 35 ? 4 : lv >= 20 ? 3 : lv >= 8 ? 2 : 1, p);
const potions = (lv) => [[lv >= 30 ? 'hpPotion' : 'hpPotion', 0.14], ['mpPotion', 0.1]];

function sp(name, model, levels, o = {}) {
  const mid = (levels[0] + levels[1]) / 2, elite = !!o.elite, boss = !!o.boss;
  const mul = boss ? 8 : elite ? 3.2 : 1;
  return {
    name, model, levels, pal: o.pal || null, scale: o.scale || 1, elite: elite || boss, boss, title: o.title,
    rank: boss ? 'boss' : elite ? 'elite' : o.rare ? 'rare' : o.aggressive === false ? 'normal' : 'aggressive',
    aggressive: o.aggressive ?? true, aggroRange: o.aggroRange ?? (o.aggressive === false ? 0 : 10), leash: o.leash ?? 34,
    speed: o.speed ?? 4.6, attackRange: o.attackRange ?? 2.0, attackCd: o.attackCd ?? 1.8, ranged: !!o.ranged,
    curve: { hp: (o.hp || 1) * mul, atk: (o.atk || 1) * (boss ? 1.8 : elite ? 1.4 : 1), def: (o.def || 1) * (elite || boss ? 1.3 : 1) },
    exp: Math.round((16 + 1.4 * mid) * (boss ? 14 : elite ? 5 : o.rare ? 3 : 1)),
    gold: [Math.round(2 + mid * 1.4) * (elite || boss ? 6 : 1), Math.round(6 + mid * 3) * (elite || boss ? 8 : 1)],
    drops: [...(o.drops || []), ...potions(mid), ...gearFor(levels[1], boss ? 0.6 : elite ? 0.18 : o.rare ? 0.08 : 0.012), ...(mid >= 13 ? [['jadeShard', elite || boss ? 0.5 : 0.03]] : [])],
    respawn: o.respawn, // undefined → RESPAWN_SECONDS (3 s)
  };
}

// The same species at other levels (a client that puts it in another hunting
// ground): everything that follows from the level is worked out again.
export function relevel(m, levels) {
  const mid = (levels[0] + levels[1]) / 2, boss = m.boss, elite = m.elite && !boss, rare = m.rank === 'rare';
  const own = m.drops.slice(0, m.drops.findIndex((d) => d[0] === 'hpPotion'));
  return {
    ...m, levels,
    exp: Math.round((16 + 1.4 * mid) * (boss ? 14 : elite ? 5 : rare ? 3 : 1)),
    gold: [Math.round(2 + mid * 1.4) * (elite || boss ? 6 : 1), Math.round(6 + mid * 3) * (elite || boss ? 8 : 1)],
    drops: [...own, ...potions(mid), ...gearFor(levels[1], boss ? 0.6 : elite ? 0.18 : rare ? 0.08 : 0.012), ...(mid >= 13 ? [['jadeShard', elite || boss ? 0.5 : 0.03]] : [])],
  };
}

export const MONSTERS = {
  // ---- Dunhuang Gate surroundings, Lv 1–20
  boar: sp('Steppe Boar', 'boar', [1, 3], { aggressive: false, pal: 'boar', drops: [['boarHide', 0.5], ['tusk', 0.25]] }),
  fox: sp('Grass Fox', 'wolf', [1, 3], { aggressive: false, pal: 'fox', scale: 0.8, hp: 0.85, speed: 5.4, drops: [['foxTail', 0.45]] }),
  jackal: sp('Sand Jackal', 'wolf', [4, 6], { pal: 'jackal', aggroRange: 9, speed: 5.2, drops: [['jackalPelt', 0.55]] }),
  crawler: sp('Sand Crawler', 'spider', [4, 6], { pal: 'sand', scale: 0.8, hp: 0.9, drops: [['spiderSilk', 0.35], ['carapace', 0.2]] }),
  bandit: sp('Ravine Bandit', 'humanoid', [7, 9], { pal: 'bandit', drops: [['banditInsignia', 0.4]] }),
  banditArcher: sp('Bandit Archer', 'humanoid', [7, 9], { pal: 'banditArcher', ranged: true, attackRange: 12, aggroRange: 13, hp: 0.8, atk: 0.9, drops: [['banditInsignia', 0.4]] }),
  wolf: sp('Grey Wolf', 'wolf', [10, 12], { pal: 'grey', scale: 1.2, speed: 5.6, drops: [['wolfPelt', 0.5]] }),
  pineSpider: sp('Pine Weaver', 'spider', [10, 12], { pal: 'forest', drops: [['spiderSilk', 0.5]] }),
  oldTusk: sp('Old Tusk', 'boar', [12, 12], { title: 'Elite', elite: true, aggressive: false, pal: 'elite', scale: 1.5, leash: 45, drops: [['oldTusk', 1], ['tusk', 1], ['ring_2', 1]] }),
  scorpion: sp('Giant Scorpion', 'scorpion', [13, 15], { pal: 'scorpion', aggroRange: 11, speed: 3.8, attackRange: 2.3, drops: [['stinger', 0.45], ['carapace', 0.35]] }),
  sandGuardian: sp('Sandstone Guardian', 'golem', [13, 15], { pal: 'sandstone', aggroRange: 8, speed: 3.2, hp: 1.3, def: 1.3, attackRange: 2.6, attackCd: 2.4, drops: [['golemCore', 0.25]] }),
  moonfang: sp('Moonfang', 'wolf', [16, 16], { title: 'Rare', rare: true, pal: 'moon', scale: 1.5, hp: 2.2, atk: 1.3, speed: 6, drops: [['moonPelt', 1]] }),
  shadowWolf: sp('Shadow Wolf', 'wolf', [16, 18], { pal: 'shadow', scale: 1.25, speed: 5.8, drops: [['wolfPelt', 0.45], ['ashDust', 0.3]] }),
  cultist: sp('Ash Cultist', 'humanoid', [16, 18], { pal: 'cultist', drops: [['ashDust', 0.45]] }),
  matriarch: sp('Ashen Matriarch', 'spider', [19, 19], { title: 'Mini-boss', elite: true, pal: 'ash', scale: 2.2, attackRange: 3.2, drops: [['spiderSilk', 1], ['ashDust', 1]] }),
  leopard: sp('Snow Leopard', 'wolf', [19, 20], { pal: 'leopard', scale: 1.15, speed: 6.2, atk: 1.1, drops: [['leopardPelt', 0.45]] }),
  passWarden: sp('Pass Warden', 'golem', [19, 20], { pal: 'granite', speed: 3.4, hp: 1.3, def: 1.3, attackRange: 2.6, attackCd: 2.4, drops: [['golemCore', 0.3]] }),
  colossus: sp('Qilian Colossus', 'golem', [20, 20], { title: 'Regional boss', boss: true, pal: 'granite', scale: 2.6, attackRange: 4, attackCd: 3, leash: 40, drops: [['golemCore', 1], ['jadeShard', 1]] }),
  // ---- the long road east and Aurelion, Lv 21–60
  marshBoar: sp('Marsh Boar', 'boar', [21, 25], { pal: 'marsh', scale: 1.2, drops: [['boarHide', 0.5], ['tusk', 0.3]] }),
  reedStalker: sp('Reed Stalker', 'wolf', [21, 25], { pal: 'reed', speed: 5.6, drops: [['wolfPelt', 0.4]] }),
  mineRaider: sp('Mine Raider', 'humanoid', [26, 30], { pal: 'miner', drops: [['copperOre', 0.5]] }),
  caveSpider: sp('Cave Spider', 'spider', [26, 30], { pal: 'cave', scale: 1.2, drops: [['spiderSilk', 0.5]] }),
  boneSoldier: sp('Bone Soldier', 'humanoid', [31, 35], { pal: 'bone', def: 1.2, drops: [['boneDust', 0.5]] }),
  rubbleGolem: sp('Rubble Golem', 'golem', [31, 35], { pal: 'rubble', hp: 1.3, def: 1.3, speed: 3.2, attackRange: 2.6, attackCd: 2.4, drops: [['golemCore', 0.3]] }),
  direWolf: sp('Dire Wolf', 'wolf', [36, 40], { pal: 'dire', scale: 1.5, speed: 6, drops: [['wolfPelt', 0.6]] }),
  highlandBoar: sp('Highland Boar', 'boar', [36, 40], { pal: 'highland', scale: 1.4, drops: [['tusk', 0.5]] }),
  mireSpider: sp('Mire Spider', 'spider', [41, 45], { pal: 'mire', scale: 1.4, drops: [['mireEssence', 0.4], ['spiderSilk', 0.3]] }),
  bogHorror: sp('Bog Horror', 'golem', [41, 45], { pal: 'bog', hp: 1.3, speed: 3.4, attackRange: 2.6, attackCd: 2.4, drops: [['mireEssence', 0.5]] }),
  frostWolf: sp('Frost Wolf', 'wolf', [46, 50], { pal: 'frost', scale: 1.35, speed: 6, drops: [['frostCrystal', 0.35], ['wolfPelt', 0.4]] }),
  iceGolem: sp('Ice Golem', 'golem', [46, 50], { pal: 'ice', hp: 1.35, def: 1.3, speed: 3.2, attackRange: 2.7, attackCd: 2.4, drops: [['frostCrystal', 0.5]] }),
  magmaScorpion: sp('Magma Scorpion', 'scorpion', [51, 55], { pal: 'magma', scale: 1.3, attackRange: 2.6, drops: [['emberCore', 0.4]] }),
  flameGolem: sp('Flame Golem', 'golem', [51, 55], { pal: 'flame', hp: 1.35, speed: 3.4, attackRange: 2.7, attackCd: 2.4, drops: [['emberCore', 0.5]] }),
  sunGuardian: sp('Sun Guardian', 'humanoid', [56, 60], { pal: 'sun', def: 1.25, hp: 1.2, drops: [['sunShard', 0.4]] }),
  // ---- the south: Great Ravine, Saltmere coast and the islands, Lv 21–56
  gorgeStalker: sp('Gorge Stalker', 'wolf', [21, 23], { pal: 'redstone', scale: 1.2, speed: 5.8, drops: [['wolfPelt', 0.45], ['redClay', 0.3]] }),
  redScorpion: sp('Redstone Scorpion', 'scorpion', [22, 25], { pal: 'redstone', scale: 1.1, attackRange: 2.4, drops: [['stinger', 0.4], ['redClay', 0.35]] }),
  marauder: sp('Canyon Marauder', 'humanoid', [26, 29], { pal: 'marauder', drops: [['banditInsignia', 0.4], ['redClay', 0.2]] }),
  marauderArcher: sp('Marauder Bowman', 'humanoid', [26, 29], { pal: 'marauder', ranged: true, attackRange: 13, aggroRange: 14, hp: 0.8, atk: 0.95, drops: [['banditInsignia', 0.4]] }),
  kasgar: sp('Warlord Kasgar', 'humanoid', [31, 31], { title: 'Elite', elite: true, pal: 'marauder', scale: 1.35, leash: 40, drops: [['kasgarHelm', 1], ['jadeShard', 1]] }),
  redGolem: sp('Redrock Golem', 'golem', [29, 31], { pal: 'redrock', hp: 1.3, def: 1.3, speed: 3.2, attackRange: 2.6, attackCd: 2.4, drops: [['golemCore', 0.3], ['redClay', 0.4]] }),
  plateauHyena: sp('Plateau Hyena', 'wolf', [32, 35], { pal: 'hyena', scale: 1.15, speed: 6, drops: [['wolfPelt', 0.5]] }),
  ravineSpider: sp('Ravine Widow', 'spider', [32, 35], { pal: 'ravine', scale: 1.3, drops: [['spiderSilk', 0.5]] }),
  echoWyrm: sp('Echo Wyrm', 'scorpion', [34, 34], { title: 'Rare', rare: true, pal: 'cave', scale: 1.8, hp: 2.4, atk: 1.3, attackRange: 3, drops: [['echoScale', 1]] }),
  shoreCrab: sp('Shore Crab', 'scorpion', [36, 39], { pal: 'crab', scale: 1.05, aggroRange: 8, speed: 3.6, attackRange: 2.2, drops: [['crabShell', 0.5], ['pearl', 0.04]] }),
  drowned: sp('Drowned Raider', 'humanoid', [38, 41], { pal: 'drowned', def: 1.1, drops: [['pearl', 0.08], ['boneDust', 0.3]] }),
  corsair: sp('Corsair', 'humanoid', [44, 47], { pal: 'corsair', drops: [['corsairCoin', 0.45]] }),
  corsairGunner: sp('Corsair Gunner', 'humanoid', [44, 47], { pal: 'corsair', ranged: true, attackRange: 14, aggroRange: 15, hp: 0.8, drops: [['corsairCoin', 0.45]] }),
  captainVane: sp('Captain Vane', 'humanoid', [48, 48], { title: 'Mini-boss', elite: true, pal: 'corsair', scale: 1.4, leash: 40, drops: [['vaneCompass', 1], ['pearl', 1], ['jadeShard', 1]] }),
  islePanther: sp('Isle Panther', 'wolf', [52, 55], { pal: 'panther', scale: 1.4, speed: 6.4, atk: 1.1, drops: [['wolfPelt', 0.5]] }),
  jungleBrute: sp('Jungle Brute', 'golem', [53, 56], { pal: 'moss', hp: 1.35, speed: 3.4, attackRange: 2.7, attackCd: 2.4, drops: [['golemCore', 0.35]] }),
  sunColossus: sp('Celestial Colossus', 'golem', [60, 60], { title: 'Regional boss', boss: true, pal: 'sun', scale: 3, attackRange: 4.5, attackCd: 3, leash: 45, drops: [['sunShard', 1], ['jadeShard', 1]] }),
};
