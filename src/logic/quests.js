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
    title: 'The Stinging Sands', giver: 'rustam', level: 6, requires: ['meadowPests'],
    text: 'Giant scorpions nest deep in the Singing Dunes and ambush my caravans. Kill four of them and the western route will be safe again.',
    done: 'My drivers will sleep easier tonight. Take this — you have earned it.',
    objectives: [{ type: 'kill', monster: 'scorpion', count: 4, label: 'Slay Giant Scorpions' }],
    reward: { exp: 1400, gold: 260, classItem: 'weapon_2' },
  },
  oldTusk: {
    title: 'The Legend of Old Tusk', giver: 'han', level: 8, requires: ['meadowPests'],
    text: 'An enormous boar called Old Tusk roams the eastern ridge. He has gored three of my guards. Bring me his ivory and the garrison will honour you.',
    done: 'By the heavens — you actually brought it back. The garrison is in your debt.',
    objectives: [{ type: 'collect', item: 'oldTusk', count: 1, label: "Bring Old Tusk's Ivory" }],
    reward: { exp: 4200, gold: 600, classItem: 'chest_3', items: [['jadeShard', 2]] },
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
