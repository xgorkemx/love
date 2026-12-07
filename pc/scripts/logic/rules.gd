class_name Rules
## Pure game rules, ported 1:1 from the shared web logic (src/logic/combat.js and
## src/world/stats.js) so both clients — and a future server — agree.

## `buffs`: fractions (atk, def, crit) as before. `mods`: the skill system's
## percent modifiers from passives and buffs (SkillBook / StatusEffects); with
## none given the result is the same as the shared web rules.
static func derive_stats(c: Dictionary, buffs := {}, mods := {}) -> Dictionary:
	var a: Dictionary = Game.ARCHETYPES[c.archetype]
	var L := clampi(int(c.get("level", 1)), 1, Game.level_cap())
	var grow := L - 1
	var STR: int = a.stats.STR + grow
	var INT: int = a.stats.INT + grow
	var DEX: int = a.stats.DEX + floori(grow * 0.5)
	var VIT: int = a.stats.VIT + floori(grow * 0.5)
	var eq := Items.equip_bonus(c)
	var max_hp: int = 80 + VIT * 12 + L * 22 + eq.hp
	var max_mp: int = 40 + INT * 10 + L * 12 + eq.mp
	var atk_base: float = (DEX * 1.4 + STR * 0.9) if c.archetype == "archer" else STR * 2.2
	var pm := func(k: String) -> float: return float(mods.get(k, 0)) / 100.0
	var st := {
		"level": L, "STR": STR, "INT": INT, "DEX": DEX, "VIT": VIT, "maxHP": max_hp, "maxMP": max_mp,
		"exp": int(c.get("exp", 0)), "expNext": Game.exp_to_next(L),
		"hit": roundi(DEX * 2 + L), "parry": roundi(DEX * 1.5 + L),
		"critChance": minf(0.5, 0.05 + DEX * 0.002 + eq.crit + buffs.get("crit", 0.0)),
		"atk": roundi((atk_base + L * 3 + eq.atk) * (1.0 + buffs.get("atk", 0.0) + pm.call("atk"))),
		"def": roundi((VIT * 1.6 + L * 2 + eq.def) * (1.0 + buffs.get("def", 0.0) + pm.call("def"))),
		"mdef": roundi((INT * 1.2 + L * 1.5 + eq.mdef) * (1.0 + pm.call("mdef"))),
		"speedBonus": eq.speed + pm.call("speed"),
	}
	if mods.is_empty():
		return st
	# skill system: magical attack, attack speed and the other modifiers
	st.critChance = minf(0.6, st.critChance + pm.call("crit"))
	st.matk = roundi((INT * 2.3 + L * 3 + eq.atk * 0.6) * (1.0 + pm.call("matk")))
	st.hit = roundi(st.hit * (1.0 + pm.call("hit")))
	for k in mods:
		if not k in ["atk", "def", "mdef", "hit", "crit", "speed", "matk"]:
			st[k] = mods[k]
	return st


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
	return {"gold": gold, "items": items}


static func death_penalty(c: Dictionary) -> int:
	var loss := roundi(Game.exp_to_next(int(c.get("level", 1))) * 0.03)
	var lost := mini(int(c.get("exp", 0)), loss)
	c.exp = int(c.get("exp", 0)) - lost
	return lost
