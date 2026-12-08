class_name Rules
## Pure game rules, ported 1:1 from the shared web logic (src/logic/combat.js and
## src/world/stats.js) so both clients — and a future server — agree.

## Player statistics live in CharacterStats (one source for the Character
## window, combat, skills and equipment); this stays as the old entry point.
static func derive_stats(c: Dictionary, buffs := {}, mods := {}) -> Dictionary:
	return CharacterStats.compute(c, buffs, mods)


static func monster_stats(key: String, level: int) -> Dictionary:
	var d: Dictionary = Game.data.monsters[key]
	var L := level - 1
	if d.has("curve") and d.curve:
		var k: Dictionary = d.curve
		return {"level": level,
			"maxHp": roundi((60 + 22 * L + 0.25 * L * L) * k.get("hp", 1)),
			"atk": roundi((10 + 4 * L + 0.07 * L * L) * k.get("atk", 1)),
			"def": roundi((4 + 1.3 * L) * k.get("def", 1)), "hit": 10 + level * 3, "parry": 6 + level * 2}
	return {"level": level, "maxHp": roundi(d.hp + d.hpPerLv * L), "atk": roundi(d.atk + d.atkPerLv * L),
		"def": roundi(d.def + d.defPerLv * L), "hit": 10 + level * 3, "parry": 6 + level * 2}


## att = {atk, hit, level, critChance, magic?}, def = {def, mdef?, parry, level} -> {miss, crit, amount}
static func roll_damage(att: Dictionary, def: Dictionary, mult := 1.0) -> Dictionary:
	var lv_diff: int = int(att.get("level", 1)) - int(def.get("level", 1))
	var hit_chance := clampf(0.88 + (att.hit - def.parry) * 0.004 + lv_diff * 0.01, 0.55, 0.99)
	if randf() > hit_chance:
		return {"miss": true, "crit": false, "amount": 0}
	var crit: bool = randf() < att.get("critChance", 0.08)
	var raw: float = att.atk * mult * (0.9 + randf() * 0.2)
	# magical attacks are reduced by magical defence, everything else by DEF
	var armour: float = float(def.get("mdef", def.def)) if att.get("magic", false) else float(def.def)
	var mitigated: float = mitigate(raw, armour, lv_diff)
	return {"miss": false, "crit": crit, "amount": maxi(1, roundi(mitigated * (1.75 if crit else 1.0)))}


## Damage left of `raw` after `armour` and the level difference.
static func mitigate(raw: float, armour: float, lv_diff: int) -> float:
	return raw * (100.0 / (100.0 + armour * 1.6)) * (1.0 + clampi(lv_diff, -10, 10) * 0.02)


static func exp_for_kill(base: float, mon_level: int, player_level: int) -> int:
	var diff := mon_level - player_level
	var f := (1.0 + mini(diff, 8) * 0.1) if diff >= 0 else maxf(0.02, 1.0 + diff * 0.15)
	return maxi(1, roundi(base * f * (1.0 + mon_level * 0.08)))


static func roll_loot(key: String) -> Dictionary:
	var d: Dictionary = Game.data.monsters[key]
	var gold := roundi(d.gold[0] + randf() * (d.gold[1] - d.gold[0]))
	var items := {}
	for drop in d.drops:
		if randf() < drop[1]:
			items[drop[0]] = items.get(drop[0], 0) + 1
	# wearable field gear of the monster's own level range (DropGear)
	for k: String in DropGear.roll(d):
		items[k] = items.get(k, 0) + 1
	return {"gold": gold, "items": items}


static func death_penalty(c: Dictionary) -> int:
	var loss := roundi(Game.exp_to_next(int(c.get("level", 1))) * 0.03)
	var lost := mini(int(c.get("exp", 0)), loss)
	c.exp = int(c.get("exp", 0)) - lost
	return lost
