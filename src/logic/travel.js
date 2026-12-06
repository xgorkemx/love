// Portal travel rules (pure). The client asks; in Phase 5 the server runs the same check.
import { CITIES } from './zones.js';

export const PORTAL_RANGE = 9;

export function ensureTravel(char) {
  char.discovered = char.discovered || {};
  for (const [id, c] of Object.entries(CITIES)) if (c.start || c.portalOpen) char.discovered[id] = true;
  return char;
}

/** Destinations shown in the portal window (every city, flagged locked/unlocked). */
export function destinations(char, from) {
  ensureTravel(char);
  return Object.entries(CITIES).filter(([id]) => id !== from).map(([id, c]) => ({ id, name: c.name, desc: c.desc, unlocked: !!char.discovered[id] }));
}

/**
 * Validate a teleport request.
 * @param s { char, from, to, pos:{x,z}, dead, inCombat }
 */
export function validateTeleport(s) {
  const from = CITIES[s.from], to = CITIES[s.to];
  if (!from || !to) return { ok: false, msg: 'Unknown destination.' };
  if (s.from === s.to) return { ok: false, msg: 'You are already here.' };
  if (s.dead) return { ok: false, msg: 'The dead cannot travel.' };
  if (s.inCombat) return { ok: false, msg: 'You cannot travel while in combat.' };
  if (Math.hypot(s.pos.x - from.portal.x, s.pos.z - from.portal.z) > PORTAL_RANGE) return { ok: false, msg: 'Step closer to the portal.' };
  if (!ensureTravel(s.char).discovered[s.to]) return { ok: false, msg: `Travel to ${to.name} on foot first to attune the portal.` };
  return { ok: true, arrive: { ...to.portal.arrive } };
}

/** Called when the player walks into a city; returns true the first time. */
export function discover(char, cityId) {
  ensureTravel(char);
  if (char.discovered[cityId]) return false;
  char.discovered[cityId] = true;
  return true;
}
