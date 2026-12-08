extends SceneTree
## Character window (C) and STR / INT acceptance test, in the real world scene with the hudtest
## account (its save is backed up and restored by the caller).
var out := (OS.get_environment("JC_SHOTS") if OS.get_environment("JC_SHOTS") != "" else OS.get_user_data_dir() + "/test_shots") + "/character/"
var fails := 0
var passes := 0
var SB
var SD
var SC
var EC
var MON


func _initialize() -> void:
	_go.call_deferred()


func wait(n: int) -> void:
	for i in n:
		await process_frame


func secs(t: float) -> void:
	await create_timer(t).timeout


func snap(n: String) -> void:
	if OS.get_environment("NOSHOTS") != "":
		return
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out + n + ".png")
	printerr("SHOT ", n)


func check(n: int, what: String, ok: bool, info := "") -> void:
	if ok:
		passes += 1
	else:
		fails += 1
	printerr("%s  #%d %s %s" % ["PASS" if ok else "FAIL", n, what, info])


func key(k: Key, down: bool) -> void:
	var e := InputEventKey.new()
	e.keycode = k
	e.physical_keycode = k
	e.pressed = down
	Input.parse_input_event(e)


func tap(k: Key, hold_frames := 1) -> void:
	key(k, true)
	await wait(hold_frames)
	key(k, false)
	await wait(3)


func fresh(arch: String, lv: int) -> Dictionary:
	var c := {"archetype": arch, "level": lv, "exp": 0, "inv": [], "gold": 0, "name": "T"}
	SB.ensure(c)
	return c


func spawn_pack(w, centre: Vector3, n: int, key_name := "boar", lvl := 3, spread := 2.2) -> Array:
	var out_m: Array = []
	for i in n:
		var a := TAU * i / n
		var p := centre + Vector3(cos(a), 0, sin(a)) * (spread if i > 0 else 0.0)
		p.y = w.terrain.height_at(p.x, p.z)
		var m = MON.new()
		w.add_child(m)
		m.add_to_group("monsters")
		m.setup(key_name, lvl, p, w.terrain, i)
		m.def = m.def.duplicate()          # test dummies: stay put unless hit
		m.def["aggressive"] = false
		m._timer = 999.0
		m.died.connect(w.player.on_monster_died)
		out_m.append(m)
	return out_m


func cast_now(p, id: String) -> void:
	var n := 0
	while p.casting != "" and n < 300:
		await process_frame
		n += 1
	var why: String = p.skill_ready(id)
	if why != "":
		printerr("   (", id, " not ready: ", why, ")")
	p.use_skill(id)


func clear_monsters(w) -> void:
	for m in get_nodes_in_group("monsters"):
		m.remove_from_group("monsters")
		m.queue_free()
	await wait(2)


var CS
var IT


func fresh_c(arch: String, lv: int) -> Dictionary:
	var c := {"archetype": arch, "level": lv, "exp": 0, "inv": [], "gold": 0, "name": "T", "equip": {}}
	SB.ensure(c)
	CS.ensure(c)
	return c


func _go() -> void:
	DirAccess.make_dir_recursive_absolute(out)
	SB = load("res://scripts/skills/skill_book.gd")
	SB.free_skills = true          # these tests use unlimited points where they do not check them
	CS = load("res://scripts/logic/character_stats.gd")
	IT = load("res://scripts/logic/items.gd")
	var G = root.get_node("Game")
	var arch := OS.get_environment("ARCH") if OS.get_environment("ARCH") != "" else "western"

	# ------------------------------------------------ pure rules, all builds
	for a in ["eastern", "western", "archer"]:
		var c := fresh_c(a, 20)
		var b: String = c.build
		check(13, "%s (%s): %d points to spend at level 20" % [a, b, CS.unspent(c)], CS.unspent(c) == 19 * CS.POINTS_PER_LEVEL)
		var s0: Dictionary = CS.compute(c)
		CS.allocate(c, "str", 1)
		var s1: Dictionary = CS.compute(c)
		check(3, "%s: +1 STR -> max HP +%d and physical attack up" % [a, roundi(CS.STR_HP)], s1.maxHP - s0.maxHP == roundi(CS.STR_HP) and s1.atk > s0.atk and s1.def >= s0.def,
			"HP %d->%d atk %d->%d" % [s0.maxHP, s1.maxHP, s0.atk, s1.atk])
		var eqa: float = float(IT.equip_bonus(c).atk)
		var exp_atk := roundi((s1.DEX * 1.4 + s1.STR * CS.STR_ATK_ARCHER) + 20 * 3 + eqa) if a == "archer" else roundi(s1.STR * CS.STR_ATK + 20 * 3 + eqa)
		check(3, "%s: physical attack follows the formula" % a, s1.atk == exp_atk, "%d vs %d" % [s1.atk, exp_atk])
		check(5, "%s: STR does not raise magical attack or MP" % a, s1.matk == s0.matk and s1.maxMP == s0.maxMP and s1.mdef == s0.mdef)
		CS.allocate(c, "int", 1)
		var s2: Dictionary = CS.compute(c)
		check(4, "%s: +1 INT -> max MP +%d and magical attack up" % [a, roundi(CS.INT_MP)], s2.maxMP - s1.maxMP == roundi(CS.INT_MP) and s2.matk == roundi(s2.INT * CS.INT_MATK + 20 * 3 + float(IT.equip_bonus(c).atk) * 0.6),
			"MP %d->%d matk %d" % [s1.maxMP, s2.maxMP, s2.matk])
		check(6, "%s: INT does not raise physical attack or HP" % a, s2.atk == s1.atk and s2.maxHP == s1.maxHP and s2.def == s1.def)
		# build recommendation spends everything in the build's ratio
		var r: Dictionary = CS.auto_distribute(c, "build")
		var share: float = float(c.attr.str) / float(CS.spent(c))
		check(8, "%s: auto (build) spends all points, STR share %.2f" % [a, share], CS.unspent(c) == 0 and absf(share - CS.BUILD_STR_SHARE[b]) < 0.05, str(c.attr))
	var cm := fresh_c("eastern", 10)
	check(7, "cannot spend more points than you have", CS.allocate(cm, "str", 28) != "" and CS.unspent(cm) == 27)
	check(7, "zero / negative amounts refused", CS.allocate(cm, "int", 0) != "" and CS.allocate(cm, "int", -3) != "" and int(cm.attr.int) == 0)
	cm.attr = {"str": -5, "int": 99}
	CS.ensure(cm)
	check(7, "tampered saves are clamped: no negative attributes or points", int(cm.attr.str) == 0 and CS.unspent(cm) >= 0)
	var cf := fresh_c("western", 20)
	CS.auto_distribute(cf, "str")
	check(8, "Full STR", int(cf.attr.str) == 57 and int(cf.attr.int) == 0)
	cf = fresh_c("western", 20)
	CS.auto_distribute(cf, "int")
	check(8, "Full INT", int(cf.attr.int) == 57 and int(cf.attr.str) == 0)
	cf = fresh_c("western", 20)
	CS.auto_distribute(cf, "balanced")
	check(8, "Balanced", absi(int(cf.attr.str) - int(cf.attr.int)) <= 1 and CS.unspent(cf) == 0, str(cf.attr))
	cf = fresh_c("western", 20)
	CS.set_mode(cf, "manual")
	CS.auto_distribute(cf)
	check(9, "Manual mode keeps every point free", CS.unspent(cf) == 57)
	# auto mode applies on level up
	cf = fresh_c("eastern", 20)
	CS.set_mode(cf, "build")
	CS.auto_distribute(cf)
	cf.level = 21
	CS.on_level_up(cf)
	check(8, "automatic mode spends the new points on level up", CS.unspent(cf) == 0 and CS.spent(cf) == 60, str(cf.attr))

	# ------------------------------------------------ in the world
	G.account = "hudtest"
	G.select_server(G.SERVERS[0])
	G.current = G.characters[0]
	var c: Dictionary = G.current
	c.archetype = arch
	c.level = 24
	c.equip = {}
	c.erase("build")
	c.erase("sp")
	c.erase("hotbar")
	c.erase("attr")
	c.erase("attr_mode")
	c.skills = {}
	c.mastery = {}
	SB.ensure(c)
	CS.ensure(c)
	change_scene_to_file("res://scenes/world.tscn")
	await wait(4)
	while current_scene == null or not current_scene.is_ready():
		await process_frame
	var w = current_scene
	var p = w.player
	var hud = w.hud
	await wait(10)
	var win = hud.char_window
	# 1 / 2 the C key
	await tap(KEY_C)
	await wait(3)
	check(1, "C opens the Character window", win.visible)
	await snap("01_character_window")
	await tap(KEY_C)
	await wait(2)
	check(2, "C again closes it", not win.visible)
	await tap(KEY_C)
	await wait(3)
	# single source: the window, combat and the player agree
	var same: Dictionary = CS.compute(c, {}, p.stat_mods())
	check(13, "player.stats == CharacterStats.compute (one source)", same.atk == p.stats.atk and same.matk == p.stats.matk and same.maxHP == p.stats.maxHP and same.def == p.stats.def)
	check(13, "window shows the live values", win._rows.max_hp.text == win._n(p.stats.maxHP) and win._rows.phys_atk.text == "%s ~ %s" % [win._n(p.stats.atkMin), win._n(p.stats.atkMax)] \
		and win._attr.str.value.text == str(p.stats.STR), "%s / %s" % [win._rows.max_hp.text, win._rows.phys_atk.text])
	var bp: Dictionary = load("res://scripts/skills/skill_combat.gd")._part("phys", "phys", 100.0, float(p.stats.atk))
	check(13, "combat uses the attack range the window shows", bp.min == p.stats.atkMin and bp.max == p.stats.atkMax, "%d~%d vs %d~%d" % [bp.min, bp.max, p.stats.atkMin, p.stats.atkMax])
	# 9 manual: the (+) buttons
	var free0: int = CS.unspent(c)
	var hp0: int = p.stats.maxHP
	var atk0: int = p.stats.atk
	var matk0: int = p.stats.matk
	win._attr.str.plus.pressed.emit()
	await wait(2)
	check(9, "(+) STR spends a point and raises HP / attack at once", CS.unspent(c) == free0 - 1 and p.stats.maxHP == hp0 + roundi(CS.STR_HP) and p.stats.atk > atk0 and p.stats.matk == matk0,
		"points %d->%d HP %d->%d" % [free0, CS.unspent(c), hp0, p.stats.maxHP])
	check(9, "the window updates immediately", win._attr.str.value.text == str(p.stats.STR) and win._points_l.text == str(CS.unspent(c)))
	var mp0: int = p.stats.maxMP
	var atk1: int = p.stats.atk
	win._attr.int.plus.pressed.emit()
	await wait(2)
	check(9, "(+) INT raises MP / magical attack, not physical attack", p.stats.maxMP == mp0 + roundi(CS.INT_MP) and p.stats.matk > matk0 and p.stats.atk == atk1)
	var tip: String = win._attr.str.row.tooltip_text
	check(13, "STR tooltip explains and previews one more point", tip.contains("Max HP") and tip.contains("→"), tip.substr(0, 80))
	# 8 automatic distribution from the window
	win._mode.select(CS.MODE_ORDER.find("build"))
	win._on_mode(CS.MODE_ORDER.find("build"))
	win._auto_btn.pressed.emit()
	await wait(2)
	check(8, "window: automatic distribution spends every point", CS.unspent(c) == 0 and win._attr.str.plus.disabled, str(c.attr))
	await snap("02_after_distribution")
	# 10 equipment bonuses update at once and go away again
	var before: Dictionary = p.stats.duplicate()
	var k := "shop_armor_chest_1"
	IT.add(c, k, 1)
	var idx := -1
	for i in c.inv.size():
		if c.inv[i] != null and c.inv[i].key == k:
			idx = i
	var why: String = IT.equip_from(c, idx, "chest")
	p.equipment_changed()
	await wait(2)
	check(10, "equipping armour raises HP and defence at once", why == "" and p.stats.maxHP > before.maxHP and p.stats.def > before.def and win._rows.max_hp.text == win._n(p.stats.maxHP),
		"%s HP %d->%d def %d->%d" % [why, before.maxHP, p.stats.maxHP, before.def, p.stats.def])
	IT.unequip(c, "chest")
	p.equipment_changed()
	await wait(2)
	check(10, "unequipping removes exactly that bonus", p.stats.maxHP == before.maxHP and p.stats.def == before.def and p.stats.mdef == before.mdef)
	# 11 passive skill bonuses
	var m0: String = "frostborn" if arch != "eastern" else "shadowblade"
	var pid: String = "fr_glacial_hide" if arch != "eastern" else "sb_edge_discipline"
	if arch == "archer":
		m0 = "frostborn"
	for i in 3:
		p.raise_mastery(m0)
	var d0: int = p.stats.def
	var pd0: float = float(p.stats.phys_dmg)
	p.learn_skill(pid)
	await wait(2)
	if pid == "fr_glacial_hide":
		check(11, "Glacial Hide's DEF%% passive raises defence once", p.stats.def > d0 and p.stats.def == CS.compute(c, {}, p.stat_mods()).def, "%d -> %d" % [d0, p.stats.def])
	else:
		check(11, "Edge Discipline adds its physical damage %% on top of STR's", is_equal_approx(float(p.stats.phys_dmg), pd0 + float(SB.passive_mods(c).get("phys_dmg", 0))), "%.2f -> %.2f" % [pd0, float(p.stats.phys_dmg)])
	# 12 save / reload
	var saved_attr: Dictionary = c.attr.duplicate()
	var saved_mode: String = c.attr_mode
	var saved_free: int = CS.unspent(c)
	p.save()
	G.load_characters()
	var c2: Dictionary = G.characters[0]
	CS.ensure(c2)
	check(12, "STR / INT, free points and the mode survive a reload", int(c2.attr.str) == int(saved_attr.str) and int(c2.attr.int) == int(saved_attr.int) and String(c2.attr_mode) == saved_mode and int(c2.stat_points) == saved_free,
		"%s %s %d vs %s %s %d" % [c2.attr, c2.attr_mode, int(c2.stat_points), saved_attr, saved_mode, saved_free])
	var r1: Dictionary = CS.compute(c2, {}, SB.passive_mods(c2))
	check(12, "reloaded character computes the same stats", r1.maxHP == p.stats.maxHP and r1.atk == p.stats.atk and r1.matk == p.stats.matk, "%d/%d %d/%d" % [r1.maxHP, p.stats.maxHP, r1.atk, p.stats.atk])
	await tap(KEY_C)
	await wait(2)
	await tap(KEY_C)
	await wait(4)
	await snap("03_reopened")
	printerr("RESULT pass=%d fail=%d" % [passes, fails])
	quit(1 if fails > 0 else 0)
