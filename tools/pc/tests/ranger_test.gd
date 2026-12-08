extends SceneTree
## Skill system acceptance test, in the real world scene with the hudtest
## account (its save is backed up and restored by the caller).
var out := (OS.get_environment("JC_SHOTS") if OS.get_environment("JC_SHOTS") != "" else OS.get_user_data_dir() + "/test_shots") + "/skills/"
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


func _go() -> void:
	DirAccess.make_dir_recursive_absolute(out)
	SB = load("res://scripts/skills/skill_book.gd")
	SB.free_skills = true          # these tests use unlimited points where they do not check them
	SD = load("res://scripts/skills/skill_data.gd")
	SC = load("res://scripts/skills/skill_combat.gd")
	MON = load("res://scripts/world/monster.gd")
	var G = root.get_node("Game")
	SB.force_normal = false
	G.account = "hudtest"
	G.select_server(G.SERVERS[0])
	G.current = G.characters[0]
	var c: Dictionary = G.current
	c.archetype = "archer"
	c.level = 24
	c.equip = load("res://scripts/logic/items.gd").default_equipment("archer", 20)
	c.erase("build")
	c.erase("sp")
	c.erase("hotbar")
	c.skills = {}
	c.mastery = {}
	SB.ensure(c)
	check(6, "archer defaults to Phantom Ranger", c.build == "phantom_ranger", c.build)
	check(7, "Ranger: meteor incompatible", SB.compatible(c, "in_meteor") != "", SB.compatible(c, "in_meteor"))
	check(7, "Ranger: Frost Nova incompatible (needs the excluded Frost Strike)", SB.compatible(c, "fr_frost_nova").contains("Frost Strike"), SB.compatible(c, "fr_frost_nova"))
	check(7, "Ranger: Blazing Fury (melee fire buff) incompatible", SB.compatible(c, "in_blazing_fury") != "")
	check(7, "Ranger: Arcanum not available", SB.mastery_compatible(c, "arcanum") != "")
	change_scene_to_file("res://scenes/world.tscn")
	await wait(4)
	while current_scene == null or not current_scene.is_ready():
		await process_frame
	var w = current_scene
	var p = w.player
	await wait(10)
	var spread := {"marksman": 24, "inferno": 16, "frostborn": 14, "stormcaller": 18}
	for m in spread:
		for i in spread[m]:
			p.raise_mastery(m)
	var plan := ["pm_true_shot", "pm_eagle_eye", "pm_twin_arrows", "pm_piercing_bolt", "pm_trinity_volley", "pm_ember_arrow",
		"pm_deadeye", "pm_rime_arrow", "pm_thunder_arrow", "pm_horizon_shot", "pm_hawk_focus", "in_flame_bolt", "fr_frost_shard", "st_thunderclap", "st_arc_chain"]
	for id in plan:
		for i in 6:
			p.learn_skill(id)
	check(24, "Ranger kit learned", SB.knows(c, "pm_thunder_arrow") and SB.knows(c, "pm_horizon_shot"), str(c.skills))
	var crit_no: float = load("res://scripts/logic/rules.gd").derive_stats(c, {}, {"matk": 0}).critChance
	check(24, "Eagle Eye adds range and crit", float(p.stats.get("range", 0)) > 0 and p.stats.critChance > crit_no, "range +%s, crit %.3f vs %.3f" % [p.stats.get("range"), p.stats.critChance, crit_no])
	var rng0: float = p.attack_range()
	var hit0: int = p.stats.hit
	p.cooldowns.clear()
	await cast_now(p, "pm_hawk_focus")
	await secs(1.3)
	check(24, "Hawk's Focus buff: longer bow range and higher hit rate", p.attack_range() > rng0 and p.stats.hit > hit0, "range %.1f -> %.1f, hit %d -> %d" % [rng0, p.attack_range(), hit0, p.stats.hit])
	await clear_monsters(w)
	var base: Vector3 = p.global_position + Vector3(0, 0, 9)
	var pack := spawn_pack(w, base, 5, "boar", 8, 2.0)
	for m in pack:
		m.stats.maxHp = 100000
		m.hp = 100000
	await wait(5)
	p.set_target(pack[0])
	p.spring.collision_mask = 0
	p.cam_dist = 12.0
	p.cam_pitch = -0.5
	var hp0: int = pack[0].hp
	await cast_now(p, "pm_trinity_volley")
	await secs(2.0)
	check(27, "bow skill (Trinity Volley) damages the target", pack[0].hp < hp0, "%d -> %d" % [hp0, pack[0].hp])
	p.cooldowns.clear()
	p.mp = p.stats.maxMP
	for attempt in 5:                  # slow chance is 50-90 %: a few arrows
		p.cooldowns.clear()
		p.mp = p.stats.maxMP
		await cast_now(p, "pm_rime_arrow")
		await secs(0.3)
		if attempt == 0:
			await snap("20_ranger_rime_arrow")
		await secs(1.4)
		if pack[0].effects.has("slow"):
			break
	check(20, "Rime Arrow (frost arrow) slows", pack[0].effects.has("slow") or pack[0].effects.has("freeze"), str(pack[0].effects.list))
	p.cooldowns.clear()
	p.mp = p.stats.maxMP
	var before := []
	for m in pack:
		before.append(m.hp)
	await cast_now(p, "pm_thunder_arrow")
	await secs(0.4)
	await snap("21_ranger_thunder_arrow")
	await secs(1.8)
	var n := 0
	for i in pack.size():
		if pack[i].hp < before[i]:
			n += 1
	check(21, "Thunder Arrow chains to other enemies", n >= 2, "%d enemies hit" % n)
	var hb: int = pack[1].hp
	p.set_target(pack[1])
	p.start_attack()
	await secs(3.0)
	check(27, "archer basic attack (arrow) hits", pack[1].hp < hb)
	p.set_target(null)
	printerr("RESULT pass=%d fail=%d" % [passes, fails])
	quit(1 if fails > 0 else 0)
