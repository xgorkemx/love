// Exports the shared game-design data (the web client's src/logic) as JSON for the
// PC client, so both read one source of truth. Run: node tools/pc/export_logic.mjs
import { writeFileSync } from 'node:fs';
import * as zones from '../../src/logic/zones.js';
import * as geo from '../../src/logic/geography.js';
import { MONSTERS } from '../../src/logic/bestiary.js';
import { ITEMS, SLOTS, RARITY, INV_SIZE, STACK } from '../../src/logic/items.js';
import { QUESTS } from '../../src/logic/quests.js';
import { SKILL_TREES, MAX_RANK } from '../../src/logic/skills.js';
import { LEVEL_CAP, RESPAWN_SECONDS } from '../../src/logic/config.js';
import { ATTACK_RANGE } from '../../src/logic/combat.js';
const out = new URL('../../pc/data/', import.meta.url);
const w = (n, o) => writeFileSync(new URL(n, out), JSON.stringify(o, null, 1));
const plain = (m) => Object.fromEntries(Object.entries(m).filter(([, v]) => typeof v !== 'function'));
w('world.json', { ...plain(zones), geography: plain(geo) });
w('monsters.json', MONSTERS);
w('items.json', { ITEMS, SLOTS, RARITY, INV_SIZE, STACK });
w('quests.json', QUESTS);
w('skills.json', { SKILL_TREES, MAX_RANK });
w('config.json', { LEVEL_CAP, RESPAWN_SECONDS, ATTACK_RANGE });
console.log('exported');
