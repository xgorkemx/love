// Class skill trees (pure rules). Each class has four skills on hotbar keys 1–4.
// type: strike (single target), aoe (around caster or target), buff (self).
export const MAX_RANK = 5;

export const SKILL_TREES = {
  eastern: [
    { key: 'risingDragon', name: 'Rising Dragon Cut', icon: '🐉', type: 'strike', level: 1, mp: 40, mpPerRank: 6, cooldown: 6, mult: 2.1, multPerRank: 0.25, range: 2.6, desc: 'A leaping two-handed cut.' },
    { key: 'whirlingLotus', name: 'Whirling Lotus', icon: '🌀', type: 'aoe', level: 3, mp: 55, mpPerRank: 7, cooldown: 10, mult: 1.4, multPerRank: 0.15, range: 2.6, radius: 3.5, center: 'self', desc: 'Spin and strike every enemy around you.' },
    { key: 'ironWill', name: 'Iron Will', icon: '🗿', type: 'buff', level: 6, mp: 50, mpPerRank: 5, cooldown: 45, duration: 30, buff: { def: 0.2 }, buffPerRank: { def: 0.05 }, desc: 'Steel your body: more Defence for 30 s.' },
    { key: 'heavenSplitter', name: 'Heaven Splitter', icon: '⚡', type: 'strike', level: 10, mp: 90, mpPerRank: 10, cooldown: 18, mult: 3.5, multPerRank: 0.4, range: 2.8, desc: 'A devastating overhead blow.' },
  ],
  western: [
    { key: 'shieldBash', name: 'Shield Bash', icon: '🛡', type: 'strike', level: 1, mp: 35, mpPerRank: 5, cooldown: 8, mult: 1.6, multPerRank: 0.2, range: 2.4, stun: 2, desc: 'Slam with the shield; stuns for 2 s.' },
    { key: 'cleave', name: 'Cleave', icon: '🪓', type: 'aoe', level: 3, mp: 50, mpPerRank: 7, cooldown: 10, mult: 1.5, multPerRank: 0.15, range: 2.6, radius: 3.5, center: 'self', desc: 'A wide sweep that hits all nearby enemies.' },
    { key: 'bulwark', name: 'Bulwark', icon: '🏰', type: 'buff', level: 6, mp: 45, mpPerRank: 5, cooldown: 45, duration: 30, buff: { def: 0.3 }, buffPerRank: { def: 0.06 }, desc: 'Brace behind your shield: much more Defence for 30 s.' },
    { key: 'judgement', name: 'Judgement', icon: '☀', type: 'strike', level: 10, mp: 85, mpPerRank: 10, cooldown: 16, mult: 3.2, multPerRank: 0.35, range: 2.6, desc: 'A radiant finishing strike.' },
  ],
  archer: [
    { key: 'piercingShot', name: 'Piercing Shot', icon: '➶', type: 'strike', level: 1, mp: 40, mpPerRank: 6, cooldown: 6, mult: 2.3, multPerRank: 0.25, range: 18, desc: 'A charged arrow.' },
    { key: 'arrowRain', name: 'Arrow Rain', icon: '🌧', type: 'aoe', level: 3, mp: 55, mpPerRank: 7, cooldown: 12, mult: 1.3, multPerRank: 0.15, range: 18, radius: 4, center: 'target', desc: 'Arrows fall on the target and everything near it.' },
    { key: 'hawkEye', name: 'Hawk Eye', icon: '🦅', type: 'buff', level: 6, mp: 45, mpPerRank: 5, cooldown: 45, duration: 30, buff: { atk: 0.2, crit: 0.08 }, buffPerRank: { atk: 0.04, crit: 0.01 }, desc: 'Sharpened focus: more Attack and Critical for 30 s.' },
    { key: 'phoenixArrow', name: 'Phoenix Arrow', icon: '🔥', type: 'strike', level: 10, mp: 90, mpPerRank: 10, cooldown: 18, mult: 3.6, multPerRank: 0.4, range: 18, desc: 'A burning arrow of immense power.' },
  ],
};

/** Skill points: one per level, plus one at level 1. */
export function totalSkillPoints(level) { return level; }
export function spentPoints(char) { return Object.values(char.skills || {}).reduce((a, b) => a + b, 0); }
export function freePoints(char) { return totalSkillPoints(char.level || 1) - spentPoints(char); }

export function ensureSkills(char) {
  if (!char.skills) {
    char.skills = {};
    // migrated / new characters: put sensible points into what they can already use
    const tree = SKILL_TREES[char.archetype];
    let pts = totalSkillPoints(char.level || 1);
    for (const s of tree) if (s.level <= (char.level || 1) && pts > 0) { char.skills[s.key] = 1; pts--; }
    for (let r = 2; r <= MAX_RANK && pts > 0; r++) for (const s of tree) if (char.skills[s.key] && pts > 0) { char.skills[s.key] = r; pts--; }
  }
  return char;
}

export function canLearn(char, s) {
  const rank = char.skills?.[s.key] || 0;
  if (rank >= MAX_RANK) return { ok: false, msg: 'Already at maximum rank.' };
  if ((char.level || 1) < s.level + rank * 2) return { ok: false, msg: `Requires level ${s.level + rank * 2}.` };
  if (freePoints(char) <= 0) return { ok: false, msg: 'No skill points left.' };
  return { ok: true };
}

export function learn(char, s) {
  const c = canLearn(char, s); if (!c.ok) return c;
  char.skills[s.key] = (char.skills[s.key] || 0) + 1;
  return { ok: true, msg: `${s.name} is now rank ${char.skills[s.key]}.` };
}

/** Values of a skill at a given rank. */
export function skillAt(s, rank) {
  const r = Math.max(1, rank) - 1;
  const out = { ...s, rank, mp: s.mp + s.mpPerRank * r, mult: s.mult ? s.mult + (s.multPerRank || 0) * r : 0 };
  if (s.buff) { out.buff = {}; for (const [k, v] of Object.entries(s.buff)) out.buff[k] = v + (s.buffPerRank?.[k] || 0) * r; }
  return out;
}

export function describe(s, rank) {
  const v = skillAt(s, rank || 1);
  const parts = [s.desc];
  if (v.mult) parts.push(`${Math.round(v.mult * 100)}% damage${s.type === 'aoe' ? ` in a ${s.radius} m radius` : ''}.`);
  if (s.stun) parts.push(`Stun ${s.stun} s.`);
  if (v.buff) parts.push(Object.entries(v.buff).map(([k, x]) => `+${Math.round(x * 100)}% ${k === 'def' ? 'Defence' : k === 'atk' ? 'Attack' : 'Critical'}`).join(', ') + ` for ${s.duration} s.`);
  parts.push(`${v.mp} MP · ${s.cooldown} s cooldown.`);
  return parts.join(' ');
}
