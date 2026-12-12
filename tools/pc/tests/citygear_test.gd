extends SceneTree
## Constantinople's gear: the weaponsmith, armourer and jeweller of the second
## city sell the Lv 32, 42 and 52 pieces (Dunhuang keeps Lv 1-24), every one a
## design of its own: its own name, its own model or body meshes.
##   godot --headless --path pc -s ../tools/pc/tests/citygear_test.gd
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
	var SH = load("res://scripts/logic/shops.gd")
	var IT = load("res://scripts/logic/items.gd")
	var EC = load("res://scripts/logic/economy.gd")
	var AS = load("res://scripts/logic/armor_shop.gd")
	var WS = load("res://scripts/logic/weapon_shop.gd")
	var JS = load("res://scripts/logic/jewelry_shop.gd")
	var AV = load("res://scripts/character/armor_visual.gd")
	var items: Dictionary = G.data.items.ITEMS
	var want := [32, 42, 52]
	check("the level cap is 60: the pieces can be worn", G.level_cap() == 60, str(G.level_cap()))
	check("the three merchants of Constantinople keep shops of their own", SH.all().has("c_weaponsmith") and SH.all().has("c_armorer") and SH.all().has("c_jeweller"))

	# --- weapons and shields
	var weapons := []
	for cat in SH.order("c_weaponsmith"):
		weapons += SH.list("c_weaponsmith", cat)
	var w_ok := weapons.size() == 15
	var w_info := "%d pieces" % weapons.size()
	for k in weapons:
		var it: Dictionary = IT.item(k)
		if not int(it.get("level", 0)) in want or SH.entry("c_weaponsmith", k).is_empty() or not SH.entry("weaponsmith", k).is_empty():
			w_ok = false
			w_info += " " + k
	check("the weaponsmith sells five lines (jian, longsword, bow, two shields) at Lv 32, 42, 52 and Dunhuang's does not", w_ok, w_info)
	var missing := []
	for k in weapons:
		if not ResourceLoader.exists("res://assets/weapons/%s.glb" % String(IT.item(k).model)):
			missing.append(k)
	check("every weapon and shield has a model of its own", missing.is_empty(), str(missing))
	var atk_up := true
	for line in WS.LINES:
		if WS.LINES[line][1] != "weapon":
			continue
		for i in range(1, WS.LEVELS.size()):
			atk_up = atk_up and int(IT.item(WS.key_for(line, i)).stats.atk) > int(IT.item(WS.key_for(line, i - 1)).stats.atk)
	check("each weapon is stronger than the one before it", atk_up)

	# --- armour: nine sets, six pieces each
	var armour := []
	for cat in SH.order("c_armorer"):
		armour += SH.list("c_armorer", cat)
	var a_ok := armour.size() == 54
	var sets := {}
	for k in armour:
		var it: Dictionary = IT.item(k)
		sets[String(it.get("set", ""))] = true
		if not int(it.get("level", 0)) in want or int(it.get("band", 0)) < AS.OWN_MESH_FROM or not SH.entry("armorer", k).is_empty():
			a_ok = false
	check("the armourer sells 54 pieces (3 kinds x 3 sets x 6 slots) at Lv 32, 42, 52", a_ok, "%d pieces" % armour.size())
	check("nine sets with nine names", sets.size() == 9, str(sets.keys()))
	var def_up := true
	for cat in AS.CATEGORY_ORDER:
		for b in range(1, AS.BANDS.size()):
			def_up = def_up and int(IT.item(AS.key_for(cat, b, "chest")).stats.pdef) > int(IT.item(AS.key_for(cat, b - 1, "chest")).stats.pdef)
	check("each set protects better than the one before it", def_up)
	# worn: each set shows meshes of its own, one per slot, on both bodies, and no other set's
	for g in ["male", "female"]:
		var av = load("res://scripts/character/avatar.gd").new()
		root.add_child(av)
		av.setup({"archetype": "western", "gender": g, "outfit": 0, "equip": {}})
		var shown_sets := {}
		var bad := []
		for cat in AS.CATEGORY_ORDER:
			for b in range(AS.OWN_MESH_FROM, AS.BANDS.size()):
				var equip := {}
				for part in AS.PARTS:
					equip[part] = AS.key_for(cat, b, part)
				av.set_equipment(equip)
				var names := []
				for mi: MeshInstance3D in av.skeleton.find_children("*", "MeshInstance3D", true, false):
					if mi.visible and String(mi.name).begins_with("A_"):
						names.append(String(mi.name))
				names.sort()
				var prefix: String = AS.mesh_prefix(cat, b)
				if names.size() != AS.PARTS.size() or not names.all(func(n): return n.begins_with(prefix)):
					bad.append("%s/%d %s" % [cat, b, str(names)])
				shown_sets[str(names)] = true
		check("%s: every set of Constantinople shows its own six meshes" % g, bad.is_empty() and shown_sets.size() == 9, str(bad))
		# the hair goes under a helmet, the body under the plates
		av.set_equipment({"chest": AS.key_for("armor", 3, "chest"), "head": AS.key_for("armor", 3, "head")})
		var torso := true
		var hair := false
		for mi: MeshInstance3D in av.skeleton.find_children("*", "MeshInstance3D", true, false):
			if String(mi.name) == "Body_Torso":
				torso = mi.visible
			if String(mi.name).begins_with("Hair_") and String(mi.name) != "Hair_Beard" and mi.visible:
				hair = true
		check("%s: the chest piece covers the torso and the helmet the hair" % g, not torso and not hair)
		av.queue_free()
	var colours := {}
	for cat in AV.LOOKS:
		for l in AV.LOOKS[cat]:
			colours["%s %s %s" % [l.main, l.trim, l.accent]] = true
	check("every set has colours of its own", colours.size() == 18, str(colours.size()))

	# --- rings
	check("the jeweller sells earrings, necklaces and rings", SH.order("c_jeweller") == ["earring", "necklace", "ring"], str(SH.order("c_jeweller")))
	var rings: Array = SH.list("c_jeweller", "ring")
	var r_ok := rings.size() == 3
	var crit := 0.0
	for i in rings.size():
		var it: Dictionary = IT.item(rings[i])
		r_ok = r_ok and int(it.level) == want[i] and String(it.slot) == "ring" and JS.scene(rings[i]) != null and float(it.stats.crit) > crit
		crit = float(it.stats.crit)
	check("three rings at Lv 32, 42, 52, each with its model, each better than the last", r_ok, str(rings))
	check("Dunhuang's jeweller keeps her own three", SH.list("jeweller", "ring").size() == 3 and SH.entry("jeweller", rings[0]).is_empty() and SH.entry("c_jeweller", "jewel_ring_1").is_empty())

	# --- earrings and necklaces of the same three sets
	var jewels: Array = []
	for cat in ["earring", "necklace"]:
		var line: Array = SH.list("c_jeweller", cat)
		var stat := "mdef"
		var j_ok := line.size() == 3
		var last := 0.0
		var models := 0
		for i in line.size():
			var it: Dictionary = IT.item(line[i])
			j_ok = j_ok and int(it.level) == want[i] and String(it.slot) == cat and String(it.set) == String(IT.item(rings[i]).set) and float(it.stats[stat]) > last
			last = float(it.stats[stat])
			if JS.scene(line[i]) != null:
				models += 1
		check("three %ss at Lv 32, 42, 52 in their rings' sets, each better than the last" % cat, j_ok, str(line))
		check("every city %s has its model" % cat, models == 3, "%d of 3" % models)
		check("Dunhuang's jeweller keeps her own three %ss" % cat, SH.list("jeweller", cat).size() == 3 and SH.entry("jeweller", line[0]).is_empty())
		jewels += line

	# --- every name is a name of its own
	var names := {}
	for k in weapons + armour + rings + jewels:
		names[String(IT.item(k).name)] = true
	check("78 pieces, 78 names", names.size() == 78, str(names.size()))

	# --- buying and wearing
	var c: Dictionary = G.new_character({"archetype": "western", "gender": "male", "hair": 0, "hairColor": 0, "skin": 0, "outfit": 0, "hat": false}, "Citytest")
	c.level = 31
	c.gold = 1000000
	var chest: String = AS.key_for("armor", 3, "chest")
	var g0 := int(c.gold)
	var r: Dictionary = EC.buy(c, "c_armorer", chest)
	check("buying a Lv 32 chest piece at the armourer", r.ok and IT.count(c, chest) == 1, str(r))
	check("the gold paid is the catalogue price", EC.TEST_MODE or g0 - int(c.gold) == int(SH.entry("c_armorer", chest).price), str(g0 - int(c.gold)))
	check("Dunhuang's armourer does not sell it", not EC.buy(c, "armorer", chest).ok)
	var idx: int = c.inv.find(c.inv.filter(func(e): return e != null and e.key == chest)[0])
	check("refused at Lv 31", IT.equip_from(c, idx) != "")
	c.level = 32
	idx = c.inv.find(c.inv.filter(func(e): return e != null and e.key == chest)[0])
	check("worn at Lv 32", IT.equip_from(c, idx) == "" and c.equip.get("chest", "") == chest)
	c.level = 52
	var ring: String = rings[2]
	check("buying and wearing the Lv 52 ring", EC.buy(c, "c_jeweller", ring).ok and IT.equip_from(c, c.inv.find(c.inv.filter(func(e): return e != null and e.key == ring)[0])) == "" and c.equip.get("ring", "") == ring)
	printerr("RESULT pass=%d fail=%d" % [passes, fails])
	quit(1 if fails > 0 else 0)
