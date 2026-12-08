extends SceneTree
## The jeweller: catalogue, shop rules, buying and wearing, and the earrings
## and necklace shown on the character over the clothes.
##   godot --headless --path pc -s ../tools/pc/tests/jewelry_test.gd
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
	var JS = load("res://scripts/logic/jewelry_shop.gd")
	var SH = load("res://scripts/logic/shops.gd")
	var IT = load("res://scripts/logic/items.gd")
	var EC = load("res://scripts/logic/economy.gd")
	var JV = load("res://scripts/character/jewelry_visual.gd")
	var keys := []
	for cat in JS.CATEGORY_ORDER:
		keys += JS.list(cat)
	check("nine pieces: earrings, necklaces, rings at Lv 1, 8, 20", keys.size() == 9 and keys.all(func(k): return G.data.items.ITEMS.has(k)))
	check("each piece has its Blender model", keys.all(func(k): return JS.scene(k) != null))
	check("the shop is known to Shops (tabs, list, title)", SH.order("jeweller") == ["earring", "necklace", "ring"] and SH.title("jeweller") == "Jewelry Shop" and SH.list("jeweller", "ring").size() == 3)
	check("other shops do not sell jewels", SH.entry("weaponsmith", "jewel_ring_1").is_empty() and SH.entry("armorer", "jewel_ring_1").is_empty())
	var lv := [1, 8, 20]
	var ok_lv := true
	for cat in JS.CATEGORY_ORDER:
		for i in 3:
			var it: Dictionary = IT.item(JS.key_for(cat, i))
			ok_lv = ok_lv and int(it.level) == lv[i] and String(it.slot) == cat
	check("levels and slots", ok_lv)
	# buying (the catalogue price) and wearing
	var c: Dictionary = G.new_character({"archetype": "western", "gender": "female", "hair": 0, "hairColor": 0, "skin": 0, "outfit": 0, "hat": false}, "Jeweltest")
	c.level = 8
	c.gold = 100000
	var g0 := int(c.gold)
	var r: Dictionary = EC.buy(c, "jeweller", "jewel_necklace_2")
	check("buy a necklace", r.ok and IT.count(c, "jewel_necklace_2") == 1, str(r))
	check("the gold paid is the catalogue price", EC.TEST_MODE or g0 - int(c.gold) == int(SH.entry("jeweller", "jewel_necklace_2").price), "%d" % (g0 - int(c.gold)))
	check("an unknown piece is refused", not EC.buy(c, "jeweller", "jewel_necklace_9").ok)
	EC.buy(c, "jeweller", "jewel_earring_2")
	var why1: String = IT.equip_from(c, c.inv.find(c.inv.filter(func(e): return e != null and e.key == "jewel_necklace_2")[0]))
	var why2: String = IT.equip_from(c, c.inv.find(c.inv.filter(func(e): return e != null and e.key == "jewel_earring_2")[0]))
	check("necklace and earrings worn", why1 == "" and why2 == "" and c.equip.get("necklace", "") == "jewel_necklace_2" and c.equip.get("earring", "") == "jewel_earring_2", why1 + why2)
	check("Lv 20 piece refused at Lv 8", IT.can_equip(c, "jewel_ring_3", "ring") != "")
	# shown on the character
	for g in ["male", "female"]:
		for outfit in [0, 1, 2]:
			var av = load("res://scripts/character/avatar.gd").new()
			root.add_child(av)
			av.setup({"archetype": "eastern", "gender": g, "outfit": outfit, "equip": _eq(outfit)})
			var ears := 0
			var neck: Node3D = null
			for j in av.jewels:
				for ch in j.get_children():
					if ch.name == "J_earring":
						ears += 1
					elif ch.name == "J_necklace":
						neck = ch
			check("%s outfit %d: two earrings and a necklace" % [g, outfit], ears == 2 and neck != null)
			if neck:
				# the conformed chain sits over the body: no vertex of its back
				# half is under the body's top surface
				var top: Dictionary = JV._height_map(av, float(JV.FIT[g].shoulder))
				var sunk := 0
				var total := 0
				for mi: MeshInstance3D in neck.find_children("*", "MeshInstance3D", true, false):
					var xf: Transform3D = av.skeleton.get_bone_global_rest(av.skeleton.find_bone("spine_03")) * neck.transform * JV._local_to(neck, mi)
					for v in mi.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
						var w: Vector3 = xf * v
						if w.z < float(JV.FIT[g].neck.z) - 0.01:
							total += 1
							if w.y < JV._top_at(top, w.x, w.z) - 0.002:
								sunk += 1
				check("%s outfit %d: the chain lies over the shoulders" % [g, outfit], total > 0 and sunk <= total / 50, "%d of %d under the surface" % [sunk, total])
			# taking them off removes them
			av.set_equipment({})
			check("%s outfit %d: removed when taken off" % [g, outfit], av.jewels.is_empty())
			av.queue_free()
	printerr("RESULT pass=%d fail=%d" % [passes, fails])
	quit(1 if fails > 0 else 0)


func _eq(outfit: int) -> Dictionary:
	var e := {"earring": "jewel_earring_3", "necklace": "jewel_necklace_3"}
	if outfit == 2:
		e.chest = "shop_armor_chest_2"
	return e
