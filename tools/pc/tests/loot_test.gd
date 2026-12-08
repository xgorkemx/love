extends SceneTree
## Monster loot: field gear of the monster's own level range (DropGear),
## ground drops that expire, and the 10-second weapon infusions.
##   godot --headless --path pc -s ../tools/pc/tests/loot_test.gd
var fails := 0
var passes := 0


func _initialize() -> void:
	_go.call_deferred()


func check(what: String, ok: bool, info := "") -> void:
	if ok:
		passes += 1
	else:
		fails += 1
	printerr("%s  %s %s" % ["PASS" if ok else "FAIL", what, info])


func _go() -> void:
	var G = root.get_node("Game")
	var DG = load("res://scripts/logic/drop_gear.gd")
	var IT = load("res://scripts/logic/items.gd")
	var RU = load("res://scripts/logic/rules.gd")
	var PS = load("res://scripts/logic/pet_store.gd")
	var II = load("res://scripts/ui/item_icon.gd")
	var DR = load("res://scripts/world/drop.gd")
	var SD = load("res://scripts/skills/skill_data.gd")
	var items: Dictionary = G.data.items.ITEMS
	# --- every line has a piece at every level
	var lines: Array = DG.lines()
	check("30 gear lines (weapons, chests, shields, boots, rings, jewels, 18 armour set pieces)", lines.size() == 30, str(lines.size()))
	var all_levels := true
	for line in lines:
		for lv in range(1, 61):
			var k: String = DG.at(line, lv)
			if k == "" or not items.has(k) or int(items[k].level) != lv:
				all_levels = false
	check("each line has a piece at every level 1-60", all_levels)
	check("a real item is used at its own level", DG.at("eastern_weapon", 8) == "eastern_weapon_2" and DG.at("set_armor_head", 9) == "shop_armor_head_2")
	# --- field pieces: stats between the real items, the look of the line
	var a2: Dictionary = items[DG.at("eastern_weapon", 2)]
	var a7: Dictionary = items[DG.at("eastern_weapon", 7)]
	check("stats grow with level between real items", int(items.eastern_weapon_1.stats.atk) < int(a2.stats.atk) and int(a2.stats.atk) < int(a7.stats.atk) and int(a7.stats.atk) < int(items.eastern_weapon_2.stats.atk))
	check("a field piece looks like its line (weaponsmith model, class)", a2.get("look") == "smith_blade_1" and a2.get("model") == "shop/blade_1" and a2.cls == ["eastern"])
	var h5: Dictionary = items[DG.at("set_protector_head", 5)]
	check("an armour set piece keeps its category, band and tint (worn look)", h5.category == "protector" and int(h5.band) == 0 and h5.has("tint"))
	var c = {"archetype": "eastern", "level": 4, "inv": [], "equip": {}}
	check("field gear obeys the level requirement", IT.can_equip(c, DG.at("eastern_weapon", 4), "weapon") == "" and IT.can_equip(c, DG.at("eastern_weapon", 5), "weapon") != "")
	check("field gear obeys the class", IT.can_equip(c, DG.at("western_weapon", 3), "weapon") != "")
	check("icons: a field piece uses its look's icon and pictogram", II._icon_key(DG.at("set_armor_head", 5)) == "shop_armor_head_1" and II.shape_for(DG.at("archer_weapon", 3)) == "bow")
	var k30: String = DG.at("set_garment_chest", 30)
	check("pickup pet filter: grade by level, kind by look", PS.grade_of(k30) == 3 and PS.equip_kind(k30) == "armor_set" and PS.equip_kind(DG.at("eastern_weapon", 3)) == "eastern_weapon")
	# --- monster drops: levels inside the monster's range, for every monster
	seed(7)
	var in_range := true
	var got := 0
	var bad := ""
	for mk in G.data.monsters:
		var d: Dictionary = G.data.monsters[mk]
		for i in 400:
			for k in DG.roll(d):
				got += 1
				var lv := int(items[k].level)
				if lv < int(d.levels[0]) or lv > int(d.levels[1]):
					in_range = false
					bad = "%s Lv %s dropped %s" % [mk, str(d.levels), k]
	check("every monster drops gear of its own level range only", in_range and got > 0, bad)
	var counts := {}
	var boar: Dictionary = G.data.monsters.boar
	for i in 4000:
		for k in DG.roll(boar):
			counts[int(items[k].level)] = counts.get(int(items[k].level), 0) + 1
	check("a Lv 1-3 monster drops Lv 1, 2 and 3 gear", counts.has(1) and counts.has(2) and counts.has(3) and counts.size() == 3, str(counts))
	var rate := float(counts.values().reduce(func(a, b): return a + b, 0)) / 4000.0
	check("normal monsters drop gear now and then (5-10 %)", rate > 0.05 and rate < 0.1, "%.3f" % rate)
	var boss := ""
	for mk in G.data.monsters:
		if G.data.monsters[mk].get("boss", false):
			boss = mk
			break
	check("a boss always drops gear", boss != "" and DG.roll(G.data.monsters[boss]).size() == DG.BOSS_ROLLS)
	var with_gear := 0
	for i in 600:
		var loot: Dictionary = RU.roll_loot("boar")
		for k in loot.items:
			if items[k].get("field", false) or items[k].get("kind", "") == "equip":
				with_gear += 1
	check("Rules.roll_loot (single player and game server) includes the gear", with_gear > 0)
	# --- ground drops expire
	check("ground drops disappear after a minute, blinking at the end", DR.LIFETIME == 60.0 and DR.FADE > 0.0 and DR.FADE < DR.LIFETIME)
	var holder := Node3D.new()
	root.add_child(holder)
	var dr = DR.spawn(holder, Vector3.ZERO, "hpPotion", 1)
	dr._process(DR.LIFETIME - 2.0)
	var blinked := false
	for i in 20:
		dr._process(0.05)
		blinked = blinked or not dr.visible
	check("a drop blinks before it goes", blinked)
	dr._process(3.0)
	check("a drop is removed when its time is up", dr.is_queued_for_deletion())
	# --- weapon infusions burn for 10 s with a cooldown
	var inf_ok := true
	for id in ["in_ember_brand", "fr_rime_edge", "st_static_edge"]:
		inf_ok = inf_ok and float(SD.value(id, "dur", 1)) == 10.0 and float(SD.value(id, "cd", 1)) == 10.0
	check("weapon infusions burn 10 s with a 10 s cooldown", inf_ok)
	printerr("RESULT %d passed, %d failed" % [passes, fails])
	quit(1 if fails > 0 else 0)
