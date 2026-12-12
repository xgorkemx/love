// Exports the shared game-design data (the web client's src/logic) as JSON for the
// PC client, so both read one source of truth. Run: node tools/pc/export_logic.mjs
import { writeFileSync } from 'node:fs';
import * as zones from '../../src/logic/zones.js';
import * as geo from '../../src/logic/geography.js';
import { MONSTERS, relevel } from '../../src/logic/bestiary.js';
import { ITEMS, SLOTS, RARITY, INV_SIZE, STACK } from '../../src/logic/items.js';
import { QUESTS } from '../../src/logic/quests.js';
import { SKILL_TREES, MAX_RANK } from '../../src/logic/skills.js';
import { LEVEL_CAP, RESPAWN_SECONDS } from '../../src/logic/config.js';
import { ATTACK_RANGE } from '../../src/logic/combat.js';
const out = new URL('../../pc/data/', import.meta.url);
const w = (n, o) => writeFileSync(new URL(n, out), JSON.stringify(o, null, 1));
const plain = (m) => Object.fromEntries(Object.entries(m).filter(([, v]) => typeof v !== 'function'));
w('world.json', { ...plain(zones), geography: plain(geo) });
// The PC and Unity clients keep these species on the plains round Constantinople,
// the hunting grounds of the city's Lv 32, 42 and 52 gear: the north field is
// Lv 30-40, the south field Lv 40-49, the east field Lv 50-58. (The web client
// has them in the Great Ravine, at the levels of the bestiary.)
const PLAINS_LEVELS = {
  marauder: [30, 32], marauderArcher: [31, 33], caveSpider: [34, 36], redGolem: [37, 39], kasgar: [40, 40],
  mineRaider: [40, 43], ravineSpider: [43, 46], boneSoldier: [46, 49], echoWyrm: [48, 48],
  rubbleGolem: [50, 53], plateauHyena: [54, 58],
};
const monsters = { ...MONSTERS };
for (const [k, lv] of Object.entries(PLAINS_LEVELS)) monsters[k] = relevel(MONSTERS[k], lv);
// the Lv 60 world boss comes back two minutes after it falls, not with the field's 3 s
monsters.sunColossus = { ...MONSTERS.sunColossus, respawn: 120 };
w('monsters.json', monsters);
w('items.json', { ITEMS, SLOTS, RARITY, INV_SIZE, STACK });
w('quests.json', QUESTS);
w('skills.json', { SKILL_TREES, MAX_RANK });
w('config.json', { LEVEL_CAP, RESPAWN_SECONDS, ATTACK_RANGE });
console.log('exported');
