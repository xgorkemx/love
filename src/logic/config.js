// Game-wide tunables shared by client and (Phase 5) server. Change here, not in callers.
export const LEVEL_CAP = 60;          // current content version; raise for future expansions
export const RESPAWN_SECONDS = 3;     // default field-monster respawn (per spawn slot)

/** Milestone rewards granted on reaching a level (every 5th level). Pure data. */
export function levelRewards(level) {
  if (level % 5 !== 0) return null;
  return { gold: level * 25, items: [['hpPotion', 5], ['mpPotion', 5]] };
}
