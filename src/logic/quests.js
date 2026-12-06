// Quest definitions and state machine (pure rules).
// Objective types: kill (monster key), collect (item key, removed on turn-in), talk (npc key).
import { countItem, removeItem, addItem, ITEMS } from './items.js';
import { grantExp } from './combat.js';

export const QUESTS = {
  welcome: {
    title: 'Dust of the Road', giver: 'rustam', turnIn: 'meilan', level: 1,
    text: 'Welcome to Dunhuang Gate, traveller. Before you head into the wilds, see Mei Lan the apothecary in the bazaar — no caravan leaves without her remedies.',
    done: 'Rustam sent you? Then take these, and come back whenever your flasks run dry.',
    objectives: [{ type: 'talk', npc: 'meilan', count: 1, label: 'Speak with Mei Lan in the bazaar' }],
    reward: { exp: 60, gold: 20, items: [['hpPotion', 3], ['mpPotion', 3]] },
  },
  meadowPests: {
    title: 'Pests in the Meadows', giver: 'han', level: 1,
    text: 'Boars from the Jade Meadows are tearing up the caravan road east of the walls. Thin them out — five should teach the rest some manners.',
    done: 'The road is clearer already. Good work.',
    objectives: [{ type: 'kill', monster: 'boar', count: 5, label: 'Slay Steppe Boars' }],
    reward: { exp: 260, gold: 60, items: [['ring_1', 1], ['hpPotion', 3]] },
  },
  tannerPelts: {
    title: 'Pelts for the Tanner', giver: 'meilan', level: 3, requires: ['welcome'],
    text: 'My cousin the tanner needs jackal pelts for waterskins. The Sand Jackals west of town have the toughest hides. Bring me four.',
    done: 'Fine pelts! My cousin will be pleased.',
    objectives: [{ type: 'collect', item: 'jackalPelt', count: 4, label: 'Collect Jackal Pelts' }],
    reward: { exp: 520, gold: 150, items: [['hpPotion', 5], ['mpPotion', 5]] },
  },
  stingingSands: {
    title: 'The Stinging Sands', giver: 'rustam', level: 12, requires: ['meadowPests'],
    text: 'Giant scorpions nest deep in the Singing Dunes and ambush my caravans. Kill four of them and the western route will be safe again.',
    done: 'My drivers will sleep easier tonight. Take this — you have earned it.',
    objectives: [{ type: 'kill', monster: 'scorpion', count: 4, label: 'Slay Giant Scorpions' }],
    reward: { exp: 1400, gold: 260, classItem: 'weapon_2' },
  },
  oldTusk: {
    title: 'The Legend of Old Tusk', giver: 'han', level: 10, requires: ['meadowPests'],
    text: 'An enormous boar called Old Tusk roams the Whispering Pines north-east of the city. He has gored three of my guards. Bring me his ivory and the garrison will honour you.',
    done: 'By the heavens — you actually brought it back. The garrison is in your debt.',
    objectives: [{ type: 'collect', item: 'oldTusk', count: 1, label: "Bring Old Tusk's Ivory" }],
    reward: { exp: 4200, gold: 600, classItem: 'chest_3', items: [['jadeShard', 2]] },
  },
  ravineBandits: {
    title: 'Bandits of the Ravine', giver: 'han', level: 7, requires: ['meadowPests'],
    text: 'Bandits have made camp in the red ravine south of the city and rob every caravan that passes. Take the South Gate, follow the Ravine Trail and break them.',
    done: 'Fewer blades on the southern road. The garrison thanks you.',
    objectives: [{ type: 'kill', monster: 'bandit', count: 6, label: 'Defeat Ravine Bandits' }, { type: 'kill', monster: 'banditArcher', count: 4, label: 'Defeat Bandit Archers' }],
    reward: { exp: 2600, gold: 240, items: [['hpPotion', 5]] },
  },
  pineWolves: {
    title: 'Howls in the Pines', giver: 'ayla', level: 10,
    text: 'Grey wolves hunt in the Whispering Pines and the hunters at the camp cannot keep them back. Cull eight of them.',
    done: 'The hunters can work again. Here, the camp pooled this for you.',
    objectives: [{ type: 'kill', monster: 'wolf', count: 8, label: 'Slay Grey Wolves' }],
    reward: { exp: 7000, gold: 380, items: [['mpPotion', 5]] },
  },
  ashCult: {
    title: 'The Ash Cult', giver: 'xiaohe', level: 16,
    text: 'Cultists in the Ashen Wood north of the city burn the forest for their rites. Stop them before the fire reaches the herb gardens.',
    done: 'The smoke is thinning. Thank you, truly.',
    objectives: [{ type: 'kill', monster: 'cultist', count: 8, label: 'Defeat Ash Cultists' }],
    reward: { exp: 16000, gold: 900, items: [['hpPotion', 10]] },
  },
  roadToAurelion: {
    title: 'The Road to Aurelion', giver: 'ayla', level: 18,
    text: 'The caravan road runs east past Willowford and the Halfway Inn to Aurelion, the white city of the west-born knights. Walk it, and report to Captain Aldric at their portal court. The portals can carry you between the cities, but the road teaches you the land.',
    done: 'A traveller from Dunhuang Gate, on foot? Welcome to Aurelion.',
    objectives: [{ type: 'talk', npc: 'aldric', count: 1, label: 'Report to Captain Aldric in Aurelion' }],
    reward: { exp: 22000, gold: 1200 },
  },
  marshBoars: {
    title: 'Trouble in Willowford', giver: 'aldric', level: 21,
    text: 'Marsh boars are trampling the fields of Willowford, the village on the caravan road. Thin the herd.',
    done: 'Willowford will have a harvest this year.',
    objectives: [{ type: 'kill', monster: 'marshBoar', count: 10, label: 'Slay Marsh Boars' }],
    reward: { exp: 30000, gold: 1500 },
  },
  boneLegion: {
    title: 'The Bone Legion', giver: 'aldric', level: 31,
    text: 'The dead of Fort Hazar walk again. Put ten of their soldiers back in the ground.',
    done: 'Grim work, well done.',
    objectives: [{ type: 'kill', monster: 'boneSoldier', count: 10, label: 'Destroy Bone Soldiers' }],
    reward: { exp: 65000, gold: 3000 },
  },
  frostWolves: {
    title: 'White Death', giver: 'maelis', level: 46,
    text: 'Frost wolves from the peaks above Aurelion are attacking the Frostspine Lodge. Drive them back and bring me crystals for my studies.',
    done: 'Remarkable specimens. The lodge is safe for now.',
    objectives: [{ type: 'kill', monster: 'frostWolf', count: 10, label: 'Slay Frost Wolves' }, { type: 'collect', item: 'frostCrystal', count: 3, label: 'Collect Frost Crystals' }],
    reward: { exp: 160000, gold: 8000 },
  },
};

export function ensureQuests(char) { char.quests = char.quests || {}; return char; }

/** 'unavailable' | 'available' | 'active' | 'complete' | 'done' */
export function questState(char, id) {
  const q = QUESTS[id], s = char.quests[id];
  if (s?.state === 'done') return 'done';
  if (s?.state === 'active') return isComplete(char, id) ? 'complete' : 'active';
  if ((char.level || 1) < q.level) return 'unavailable';
  if ((q.requires || []).some((r) => char.quests[r]?.state !== 'done')) return 'unavailable';
  return 'available';
}

export function progress(char, id) {
  const q = QUESTS[id], s = char.quests[id];
  return q.objectives.map((o, i) => {
    const have = o.type === 'collect' ? countItem(char, o.item) : (s?.progress?.[i] || 0);
    return { ...o, have: Math.min(have, o.count), done: have >= o.count };
  });
}

export function isComplete(char, id) { return progress(char, id).every((o) => o.done); }

export function accept(char, id) {
  if (questState(char, id) !== 'available') return { ok: false, msg: 'You cannot take this quest yet.' };
  char.quests[id] = { state: 'active', progress: QUESTS[id].objectives.map(() => 0) };
  return { ok: true, msg: `Quest accepted: ${QUESTS[id].title}` };
}

export function abandon(char, id) {
  if (char.quests[id]?.state !== 'active') return { ok: false };
  delete char.quests[id];
  return { ok: true, msg: `Quest abandoned: ${QUESTS[id].title}` };
}

/** Event hooks. Return list of quest ids whose progress changed. */
export function onKill(char, monsterKey) {
  const changed = [];
  for (const [id, s] of Object.entries(char.quests)) {
    if (s.state !== 'active') continue;
    QUESTS[id].objectives.forEach((o, i) => {
      if (o.type === 'kill' && o.monster === monsterKey && s.progress[i] < o.count) { s.progress[i]++; changed.push(id); }
    });
  }
  return changed;
}
export function onTalk(char, npcKey) {
  const changed = [];
  for (const [id, s] of Object.entries(char.quests)) {
    if (s.state !== 'active') continue;
    QUESTS[id].objectives.forEach((o, i) => { if (o.type === 'talk' && o.npc === npcKey && s.progress[i] < o.count) { s.progress[i] = o.count; changed.push(id); } });
  }
  return changed;
}

export function turnInNpc(id) { return QUESTS[id].turnIn || QUESTS[id].giver; }

/** Hand in a finished quest. Returns { ok, msg, levels, reward } */
export function turnIn(char, id) {
  const q = QUESTS[id];
  if (questState(char, id) !== 'complete') return { ok: false, msg: 'The task is not finished yet.' };
  const items = [...(q.reward.items || [])];
  if (q.reward.classItem) items.push([`${char.archetype}_${q.reward.classItem}`, 1]);
  const needSlots = items.filter(([k]) => ITEMS[k]).length;
  if (char.inv.filter((e) => !e).length < needSlots) return { ok: false, msg: 'Make room in your bag first.' };
  for (const o of q.objectives) if (o.type === 'collect') removeItem(char, o.item, o.count);
  for (const [k, n] of items) addItem(char, k, n);
  char.gold = (char.gold || 0) + (q.reward.gold || 0);
  const levels = grantExp(char, q.reward.exp || 0);
  char.quests[id] = { state: 'done' };
  return { ok: true, msg: `Quest complete: ${q.title}`, levels, reward: { ...q.reward, items } };
}
