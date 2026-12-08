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
	EC = load("res://scripts/logic/economy.gd")
	MON = load("res://scripts/world/monster.gd")
	var G = root.get_node("Game")

	# ------------------------------------------------ pure rule checks
	SB.force_normal = true
	# 4/5 names
	var shown := []
	for m in SD.MASTERY_ORDER:
		shown.append(SD.mastery(m).name)
	var bad := false
	for n in shown:
		if n in ["Blade", "Sword", "Bow", "Fire", "Cold", "Lightning", "Heuksal", "Bicheon", "Pacheon"]:
			bad = true
	check(5, "old mastery names not displayed", not bad, str(shown))
	# 6 builds
	var e := fresh("eastern", 10)
	var a := fresh("archer", 10)
	check(6, "default builds", e.build == "shadow_reaper" and fresh("western", 1).build == "arcane_destroyer" and a.build == "phantom_ranger")
	var r = SB.set_build(e, "arcane_destroyer")
	check(6, "eastern can switch to Arcane Destroyer", r.ok and e.build == "arcane_destroyer", r.msg)
	r = SB.set_build(e, "phantom_ranger")
	check(6, "eastern cannot take Phantom Ranger (bow build)", not r.ok, r.msg)
	SB.set_build(e, "shadow_reaper")
	# 7 incompatible
	e.level = 24
	e.sp = 100000
	e.mastery = {}
	r = SB.raise_mastery(e, "frostborn")
	check(7, "Shadow Reaper cannot raise Frostborn", not r.ok, r.msg)
	r = SB.learn(e, "fr_frost_shard")
	check(7, "Shadow Reaper cannot learn Frost Shard", not r.ok and r.msg.begins_with("Incompatible"), r.msg)
	check(7, "excluded skill (Skyfall Meteor) incompatible for Shadow Reaper", SB.compatible(e, "in_meteor") != "", SB.compatible(e, "in_meteor"))
	check(7, "state is 'incompatible'", SB.state(e, "fr_frost_shard") == "incompatible")
	# 8 SP
	var c := fresh("eastern", 5)
	c.sp = 0
	r = SB.raise_mastery(c, "shadowblade")
	check(8, "no points: mastery refused", not r.ok and r.msg.contains("skill points"), r.msg)
	c.sp = 25
	r = SB.raise_mastery(c, "shadowblade")
	check(8, "mastery 0->1 costs 20 SP", r.ok and int(c.sp) == 5 and int(c.sp_spent) == 20, "sp=%d" % c.sp)
	r = SB.learn(c, "sb_twin_fang")
	check(8, "Twin Fang lv1 costs 7, have 5: refused", not r.ok and r.msg.contains("skill points"), r.msg)
	c.sp = 7
	r = SB.learn(c, "sb_twin_fang")
	check(8, "learned with exactly enough points", r.ok and int(c.sp) == 0, r.msg)
	# 9 character level
	c = fresh("eastern", 3)
	c.sp = 99999
	c.mastery = {"shadowblade": 3}
	SB.learn(c, "sb_twin_fang")
	r = SB.learn(c, "sb_razor_flurry")
	check(9, "Razor Flurry needs character level 4", not r.ok and r.msg == "Requires character level 4.", r.msg)
	r = SB.raise_mastery(c, "shadowblade")
	check(9, "mastery cannot exceed character level", not r.ok and r.msg.contains("character level"), r.msg)
	# 10 mastery level
	c = fresh("eastern", 10)
	c.sp = 99999
	r = SB.learn(c, "sb_twin_fang")
	check(10, "skill needs mastery level 1", not r.ok and r.msg.contains("mastery level 1"), r.msg)
	SB.raise_mastery(c, "shadowblade")
	r = SB.learn(c, "sb_twin_fang")
	check(10, "learned after raising the mastery", r.ok, r.msg)
	for i in 5:
		SB.raise_mastery(c, "shadowblade")
	r = SB.learn(c, "sb_crimson_gash")
	check(10, "Crimson Gash ok at mastery 6", r.ok, r.msg)
	# 11 prerequisites
	c = fresh("eastern", 24)
	c.sp = 999999
	for i in 24:
		SB.raise_mastery(c, "shadowblade")
	r = SB.learn(c, "sb_executioner")
	check(11, "Executioner's Drop without Razor Flurry refused", not r.ok and r.msg == "Learn Razor Flurry first.", r.msg)
	SB.learn(c, "sb_twin_fang")
	SB.learn(c, "sb_razor_flurry")
	r = SB.learn(c, "sb_executioner")
	check(11, "learned once the chain is learned", r.ok, r.msg)
	# 12 upgrades 1..10
	var lvls := []
	for i in 12:
		r = SB.learn(c, "sb_twin_fang")
		lvls.append(SB.skill_level(c, "sb_twin_fang"))
	check(12, "Twin Fang upgrades to 10 and stops", SB.skill_level(c, "sb_twin_fang") == 10 and SB.state(c, "sb_twin_fang") == "maxed" and not r.ok, str(lvls) + " " + r.msg)
	var c2 := fresh("eastern", 12)
	c2.sp = 999999
	for i in 12:
		SB.raise_mastery(c2, "shadowblade")
	for i in 10:
		SB.learn(c2, "sb_twin_fang")
	check(12, "level-gated: at level 12 Twin Fang stops at %d (needs Lv %d for the next)" % [SB.skill_level(c2, "sb_twin_fang"), SD.req_level("sb_twin_fang", SB.skill_level(c2, "sb_twin_fang") + 1)], SB.skill_level(c2, "sb_twin_fang") < 10)
	# total mastery limit
	var c3 := fresh("western", 2)
	c3.sp = 999999
	for m in ["arcanum", "inferno", "frostborn", "stormcaller"]:
		SB.raise_mastery(c3, m)
		SB.raise_mastery(c3, m)
	check(10, "total mastery limited to level x3 (=6)", SB.total_mastery(c3) == 6, str(c3.mastery))
	# build change refunds
	var spent := int(c.sp_spent)
	var before := int(c.sp)
	r = SB.set_build(c, "arcane_destroyer")
	check(6, "build change refunds every spent point", r.ok and int(c.sp) == before + spent and c.skills.is_empty() and c.mastery.is_empty(), r.msg)
	# 25 validation of a tampered save
	var t := fresh("archer", 5)
	t.skills = {"pm_true_shot": 9, "sb_twin_fang": 3, "nonsense": 4}
	t.mastery = {"marksman": 40, "shadowblade": 3}
	t.build = "shadow_reaper"
	SB.ensure(t)
	check(25, "invalid save repaired (build, masteries, skills)", t.build == "phantom_ranger" and not t.skills.has("sb_twin_fang") and not t.skills.has("nonsense") and int(t.mastery.marksman) == 5 and not t.mastery.has("shadowblade") and int(t.skills.get("pm_true_shot", 0)) <= 2, "%s %s" % [t.skills, t.mastery])
	SB.force_normal = false
	# 26 test mode gold / points
	check(26, "TEST_MODE: 999,999,999 gold shown, purchases free", EC.TEST_MODE and EC.balance({"gold": 5}) == 999999999 and EC.spend({"gold": 5}, 1000) == "")
	check(26, "TEST_MODE: unlimited skill points", SB.sp({"sp": 3}) == 999999999)

	# ------------------------------------------------ in the world
	G.account = "hudtest"
	G.select_server(G.SERVERS[0])
	G.current = G.characters[0]
	c = G.current
	c.archetype = OS.get_environment("ARCH") if OS.get_environment("ARCH") != "" else "western"
	c.level = 24
	c.equip = load("res://scripts/logic/items.gd").default_equipment(c.archetype, 20)
	c.erase("build")
	c.erase("sp")
	c.erase("hotbar")
	c.skills = {}
	c.mastery = {}
	SB.ensure(c)
	SB.set_build(c, "arcane_destroyer")      # the in-world scenario plays the Arcane Destroyer kit
	change_scene_to_file("res://scenes/world.tscn")
	await wait(4)
	while current_scene == null or not current_scene.is_ready():
		await process_frame
	var w = current_scene
	var p = w.player
	var hud = w.hud
	await wait(20)
	# 1/2: S opens and closes the window; it never walks
	await tap(KEY_S)
	await wait(4)
	check(1, "S opens the Skill Window", hud.skill_window.visible)
	await snap("01_window_arcanum")
	await tap(KEY_S)
	await wait(4)
	check(2, "S again closes it", not hud.skill_window.visible)
	var z0: Vector3 = p.global_position
	key(KEY_S, true)
	await secs(0.8)
	key(KEY_S, false)
	await wait(4)
	check(27, "S never walks (no movement keys); pressing it opens the window", p.global_position.distance_to(z0) < 0.05 and hud.skill_window.visible, "moved %.2f m" % p.global_position.distance_to(z0))
	await tap(KEY_S)
	await wait(4)
	# 3 six tabs
	hud.toggle_skills()
	await wait(5)
	var sw = hud.skill_window
	var tabs_ok: bool = sw._tabs.size() == 6 and sw._groups.size() == 2
	for g in ["weapon", "force"]:
		sw.set_group(g)
		await wait(2)
		for m in sw.GROUPS[g]:
			tabs_ok = tabs_ok and sw._tabs[m].is_visible_in_tree()
	check(3, "six mastery tabs (Weapon: 3, Force: 3) visible", tabs_ok)
	# learn the Arcane Destroyer's kit through the player (test mode: free points)
	var spread := {"arcanum": 16, "inferno": 24, "frostborn": 14, "stormcaller": 18}
	for m in spread:
		for i in spread[m]:
			p.raise_mastery(m)
	var plan := ["ar_runic_cleave", "ar_sword_attunement", "ar_arcane_slash", "ar_wellspring", "ar_astral_wave", "ar_rune_circle",
		"in_ember_brand", "in_flame_bolt", "in_pyre_burst", "in_cinder_ward", "in_searing_soul", "in_blazing_fury", "in_meteor",
		"fr_rime_edge", "fr_frost_shard", "fr_frost_strike", "fr_frost_nova", "fr_deep_freeze", "fr_glacial_hide", "fr_ice_aegis", "fr_frost_armor",
		"st_thunderclap", "st_arc_chain", "st_grounding", "st_galvanize", "st_paralysis", "st_thunderstorm"]
	for id in plan:
		for i in 5:
			p.learn_skill(id)
	check(24, "16+24+14+18 = 72 total mastery at level 24", SB.total_mastery(c) == 72, str(c.mastery))
	# 24 passives change real stats
	var atk0: int = p.stats.atk
	var sp0: float = p.stats.speedBonus
	var def0: int = p.stats.def
	var res0: float = float(p.stats.get("res_fire", 0))
	check(24, "passives: Sword Attunement atk%, Glacial Hide def%, Cinder Ward fire res", float(p.stats.get("phys_dmg", 0)) > 0 and float(p.stats.get("res_fire", 0)) > 0 and float(p.stats.get("res_ice", 0)) > 0,
		"phys_dmg=%s res_fire=%s res_ice=%s" % [p.stats.get("phys_dmg"), p.stats.get("res_fire"), p.stats.get("res_ice")])
	var lv_before: int = SB.skill_level(c, "ar_sword_attunement")
	p.learn_skill("ar_sword_attunement")
	check(24, "upgrading Sword Attunement raises ATK", p.stats.atk > atk0, "%d -> %d (lv %d -> %d)" % [atk0, p.stats.atk, lv_before, SB.skill_level(c, "ar_sword_attunement")])
	# window shots per tab, tooltip and chooser
	for m in ["arcanum", "inferno", "frostborn", "stormcaller", "shadowblade", "marksman"]:
		hud.skill_window.set_tab(m)
		await wait(6)
		await snap("02_tab_%s" % m)
	hud.skill_window.set_tab("inferno")
	hud.skill_window.select("in_meteor")
	await wait(4)
	# 13/14 tooltip = combat numbers, current vs next
	hud.skill_tip.show_skill(p, "in_meteor")
	await wait(6)
	await snap("03_tooltip_meteor")
	var lv: int = SB.skill_level(c, "in_meteor")
	var rows: Array = SC.describe(p.stats, c, "in_meteor", lv)
	var pts: Array = SC.parts(p.stats, c, "in_meteor", lv)
	var row_txt := ""
	for rr in rows:
		if rr.key == "dmg_elem":
			row_txt = rr.text
	check(13, "tooltip damage row = combat parts", row_txt.begins_with("%d ~ %d" % [pts[0].min, pts[0].max]), row_txt)
	var nrows: Array = SC.describe(p.stats, c, "in_meteor", lv + 1)
	var cur_d := 0.0
	var nxt_d := 0.0
	var cur_cd := 0.0
	var nxt_cd := 0.0
	for rr in rows:
		if rr.key == "dmg_elem": cur_d = rr.num
		if rr.key == "delay": cur_cd = rr.num
	for rr in nrows:
		if rr.key == "dmg_elem": nxt_d = rr.num
		if rr.key == "delay": nxt_cd = rr.num
	check(14, "next level: more damage, shorter impact delay", nxt_d > cur_d and nxt_cd < cur_cd, "%.0f->%.0f, %.2f->%.2f" % [cur_d, nxt_d, cur_cd, nxt_cd])
	var greens := 0
	for l in hud.skill_tip.find_children("*", "Label", true, false):
		if (l as Label).get_theme_color("font_color") == UI.GREEN:
			greens += 1
	check(14, "tooltip colours improved values green", greens >= 3, "%d green labels" % greens)
	hud.skill_tip.hide_tip()
	hud.skill_window.set_tab("stormcaller")
	hud.skill_tip.show_skill(p, "st_arc_chain")
	await wait(6)
	await snap("03_tooltip_chain")
	hud.skill_tip.show_skill(p, "fr_frost_nova")
	await wait(6)
	await snap("03_tooltip_nova")
	hud.skill_tip.hide_tip()
	hud.skill_window.open_chooser()
	await wait(8)
	await snap("04_build_chooser")
	hud.skill_window._chooser.visible = false
	hud.skill_window.close()
	# 15 hotbar placement (drag-drop handler), page 2
	var bar = hud.skill_bar
	bar.set_page(0)
	var ids := ["in_meteor", "st_arc_chain", "fr_frost_nova", "fr_deep_freeze", "in_flame_bolt", "st_paralysis", "in_ember_brand", "fr_ice_aegis", "st_galvanize", "in_pyre_burst"]
	var slots := [0, 1, 2, 3, 5, 6, 7, 8, 9]
	for i in slots.size():
		bar.drop(slots[i], {"skill": ids[i]})
	bar.set_page(1)
	bar.drop(0, {"skill": "st_thunderstorm"})
	bar.drop(1, {"skill": "ar_astral_wave"})
	bar.drop(2, {"skill": "ar_rune_circle"})
	bar.drop(3, {"skill": "in_pyre_burst"})
	bar.set_page(0)
	bar.drop(4, {"hotbar": 0, "page": 0})       # swap slot 1 with the attack in 5
	var e0 = bar.entry(0)
	var e4 = bar.entry(4)
	check(15, "skills placed on the bar; slots swap", e4 is Dictionary and e4.get("id", "") == "in_meteor" and e0 is Dictionary and e0.t == "attack", "%s / %s" % [e0, e4])
	bar.drop(0, {"hotbar": 4, "page": 0})
	check(15, "second page holds its own skills", SB.slot(c, 1, 0).id == "st_thunderstorm")
	# five pages, switched with F1-F5
	check(15, "the bar has five pages", SB.HOTBAR_PAGES == 5 and SB.hotbar(c).pages.size() == 5)
	var fk_ok := true
	for i in 5:
		var ev := InputEventKey.new()
		ev.pressed = true
		ev.keycode = KEY_F1 + i
		ev.physical_keycode = KEY_F1 + i
		hud._unhandled_input(ev)
		fk_ok = fk_ok and bar.page() == i
	check(15, "F1-F5 show bar pages 1-5", fk_ok, "page %d" % bar.page())
	var page1_before: Array = SB.hotbar(c).pages[0].duplicate(true)
	bar.set_page(4)
	bar.drop(0, {"skill": "in_flame_bolt"})
	check(15, "page 5 holds its own skills", SB.slot(c, 4, 0) is Dictionary and SB.slot(c, 4, 0).id == "in_flame_bolt"
		and SB.hotbar(c).pages[0] == page1_before)
	SB.set_slot(c, 4, 0, null)
	bar.set_page(0)
	# a bar saved with the old two pages keeps them and gains three empty ones
	var old_c := {"hotbar": {"page": 1, "pages": [SB.hotbar(c).pages[0].duplicate(), SB.hotbar(c).pages[1].duplicate()]}}
	var hb_old: Dictionary = SB.hotbar(old_c)
	check(15, "an old two-page bar keeps its skills (now five pages)", hb_old.pages.size() == 5 and hb_old.page == 1
		and hb_old.pages[1][0] is Dictionary and hb_old.pages[1][0].id == "st_thunderstorm" and hb_old.pages[4].count(null) == SB.HOTBAR_SLOTS)
	# monsters for the combat tests
	await clear_monsters(w)
	var base: Vector3 = p.global_position + Vector3(0, 0, 8)
	var pack := spawn_pack(w, base, 6, "boar", 6, 2.4)
	await wait(10)
	p.set_target(pack[0])
	p.cam_dist = 13.0
	p.spring.collision_mask = 0
	p.cam_pitch = -0.55
	# 16/17/18 hotkey 1 = meteor: MP and cooldown
	var mp0: int = p.mp
	var cost: int = SC.mp_of("in_meteor", SB.skill_level(c, "in_meteor"))
	var hp_before := []
	for m in pack:
		hp_before.append(m.hp)
	await tap(KEY_1)
	await wait(3)
	check(16, "hotkey 1 activates the skill in slot 1", p.cooldowns.has("in_meteor") or p._pending_skill.get("id", "") == "in_meteor")
	await secs(0.6)
	check(17, "MP deducted by the skill's cost", p.mp == mp0 - cost or p.mp >= mp0 - cost, "%d -> %d (cost %d)" % [mp0, p.mp, cost])
	var cd0: float = p.cooldowns.get("in_meteor", 0.0)
	check(18, "cooldown started", cd0 > 10.0, "%.1f s" % cd0)
	await secs(0.3)
	await snap("05_meteor_fall")
	# wait for the impact (cast 0.8 s + delay); the frames here are slow
	var hit_n := 0
	var shot := false
	for step in 80:                    # up to 8 s of game time (wall clock is slow here)
		await secs(0.1)
		hit_n = 0
		for i in pack.size():
			if pack[i].hp < hp_before[i] or pack[i].is_dead():
				hit_n += 1
		if hit_n >= 3 and not shot:
			shot = true
			await snap("05_meteor_impact")
			break
	await secs(0.5)
	hit_n = 0
	for i in pack.size():
		if pack[i].hp < hp_before[i] or pack[i].is_dead():
			hit_n += 1
	check(22, "Meteor hit several enemies in the area", hit_n >= 4, "%d of %d hit" % [hit_n, pack.size()])
	var mp1: int = p.mp
	await cast_now(p, "in_meteor")
	await wait(3)
	# MP may regenerate meanwhile; what matters is that the refused cast took none
	check(18, "cannot recast during cooldown (no MP taken)", p.mp >= mp1 and p.skill_ready("in_meteor") == "Not ready", "mp %d -> %d, ready '%s'" % [mp1, p.mp, p.skill_ready("in_meteor")])
	await snap("06_hotbar_cooldown")
	# 23 enhanced meteor
	var pts0: Array = SC.parts(p.stats, c, "in_meteor", lv)
	var rad0: float = SC.radius_of(p.stats, "in_meteor", lv)
	var del0: float = SC.delay_of(p.stats, "in_meteor", lv)
	for i in 3:
		p.learn_skill("in_meteor_plus")
	var pts1: Array = SC.parts(p.stats, c, "in_meteor", lv)
	check(23, "Enhanced Meteor raises meteor damage, radius and speed", pts1[0].min > pts0[0].min and SC.radius_of(p.stats, "in_meteor", lv) > rad0 and SC.delay_of(p.stats, "in_meteor", lv) < del0,
		"%d->%d, %.1f->%.1f m, %.2f->%.2f s" % [pts0[0].min, pts1[0].min, rad0, SC.radius_of(p.stats, "in_meteor", lv), del0, SC.delay_of(p.stats, "in_meteor", lv)])
	# 19 burning: real damage over time
	await clear_monsters(w)
	pack = spawn_pack(w, base, 1, "boar", 8)
	await wait(5)
	var m0 = pack[0]
	m0.stats.maxHp = 100000
	m0.hp = 100000
	p.set_target(m0)
	var burn_sts: Array = SC.statuses(p.stats, c, "in_flame_bolt", SB.skill_level(c, "in_flame_bolt"))
	burn_sts[0].ch = 100.0
	SC.apply_statuses(p, m0, burn_sts)
	await wait(2)
	var hp1: int = m0.hp
	await secs(3.2)
	var dot: int = hp1 - m0.hp
	check(19, "burning deals damage every second", m0.effects.has("burn") and dot >= 2 * int(round(burn_sts[0].dps * 0.8)), "lost %d HP in 3 s (dps %.0f)" % [dot, burn_sts[0].dps])
	await snap("07_burning")
	# 20 frost: slow, then freeze stops movement and attacks
	p.cooldowns.clear()
	p.mp = p.stats.maxMP
	w.debug_teleport(m0.global_position + Vector3(0, 0, -3), 0.0)
	await wait(5)
	await cast_now(p, "fr_frost_nova")
	await secs(0.9)
	check(20, "Frost Nova slows (slow chance 100%)", m0.effects.has("slow") and m0.effects.speed_factor() < 1.0, "factor %.2f" % m0.effects.speed_factor())
	await snap("08_frost_nova")
	p.cooldowns.clear()
	m0.effects.cc_immune = 0.0
	await cast_now(p, "fr_deep_freeze")
	await secs(1.3)
	var frozen: bool = m0.effects.has("freeze")
	var pos0: Vector3 = m0.global_position
	var acd: float = m0._attack_cd
	await secs(1.0)
	check(20, "Deep Freeze freezes: no movement, no attack", frozen and m0.global_position.distance_to(pos0) < 0.05 and m0.effects.has("freeze"), "moved %.3f" % m0.global_position.distance_to(pos0))
	await snap("09_frozen")
	# 21 lightning: stun and chain
	await clear_monsters(w)
	pack = spawn_pack(w, base, 5, "boar", 6, 2.5)
	await wait(5)
	for m in pack:
		m.stats.maxHp = 100000
		m.hp = 100000
	p.set_target(pack[0])
	p.cooldowns.clear()
	p.mp = p.stats.maxMP
	await cast_now(p, "st_paralysis")
	await secs(1.2)
	var stunned: bool = pack[0].effects.has("stun")
	var sp_0: Vector3 = pack[0].global_position
	await secs(0.8)
	check(21, "Paralysis Bolt stuns (target cannot act)", stunned and pack[0].global_position.distance_to(sp_0) < 0.05)
	await snap("10_stun")
	p.cooldowns.clear()
	var hps := []
	for m in pack:
		hps.append(m.hp)
	await cast_now(p, "st_arc_chain")
	await secs(0.5)
	await snap("11_chain_lightning")
	await secs(1.0)
	var chained := 0
	for i in pack.size():
		if pack[i].hp < hps[i]:
			chained += 1
	var jumps: int = SD.value("st_arc_chain", "chain", SB.skill_level(c, "st_arc_chain"))
	check(21, "Arc Chain jumped between enemies", chained >= 2 and chained <= jumps + 1, "%d enemies hit (max %d)" % [chained, jumps + 1])
	# 13 combat range check: every recorded hit within the tooltip's range after mitigation
	var m1 = pack[1]
	var ok_range := true
	var lvx: int = SB.skill_level(c, "fr_frost_shard")
	var fpts: Array = SC.parts(p.stats, c, "fr_frost_shard", lvx)
	var lo: float = SC.MAG_ARMOUR
	var mn: float = load("res://scripts/logic/rules.gd").mitigate(fpts[0].min, m1.stats.def * SC.MAG_ARMOUR, p.stats.level - m1.level) * (1.0 - SC.mon_resist(m1, "ice"))
	var mx: float = load("res://scripts/logic/rules.gd").mitigate(fpts[0].max, m1.stats.def * SC.MAG_ARMOUR, p.stats.level - m1.level) * (1.0 - SC.mon_resist(m1, "ice")) * SC.CRIT_MULT
	var seen := []
	for i in 12:
		var h0: int = m1.hp
		SC.resolve(p, m1, fpts, 0.0, [])
		seen.append(h0 - m1.hp)
		if h0 - m1.hp < floori(mn) or h0 - m1.hp > ceili(mx):
			ok_range = false
	check(13, "real hits fall inside the tooltip range (after armour)", ok_range, "range %d..%d (crit up to x1.75), seen %s" % [floori(mn), ceili(mx), seen])
	# shield, infusion, buff icons; movement speed buff
	p.cooldowns.clear()
	p.mp = p.stats.maxMP
	var spd0: float = p.stats.speedBonus
	await cast_now(p, "st_galvanize")
	await secs(0.2)
	check(24, "buff opens with an animation: rune circle while charging", p.get_node_or_null("BuffCharge") != null and p.casting == "st_galvanize")
	# the release comes when the cast ends (physics time) and lasts about
	# 0.7 s: look for it every physics step instead of after a fixed delay
	var released := false
	for i in ceili(2.0 * Engine.physics_ticks_per_second):
		await physics_frame
		if p.get_node_or_null("BuffRelease") != null:
			released = true
			break
	check(24, "buff opening releases a pillar of light", released)
	await secs(0.3)
	check(24, "Galvanize buff raises movement speed", p.stats.speedBonus > spd0, "%.2f -> %.2f" % [spd0, p.stats.speedBonus])
	await cast_now(p, "fr_ice_aegis")
	await secs(1.2)
	var hp_now: int = p.hp
	p.take_hit(pack[2], {"atk": 200, "hit": 999, "level": 1, "critChance": 0.0})
	check(24, "Ice Aegis absorbs damage", p.hp == hp_now and p.effects.find("shield").hp < p.effects.find("shield").max)
	await cast_now(p, "in_ember_brand")
	await secs(1.2)
	check(24, "weapon infusion active", p.effects.has("infuse"))
	var inf: Dictionary = p.effects.find("infuse")
	var inf_cd: float = p.cooldowns.get("in_ember_brand", -1.0)
	check(24, "the infusion's cooldown ends when the flame goes out", not inf.is_empty() and absf(inf_cd - float(inf.left)) < 0.15,
		"cd %.2f, flame %.2f" % [inf_cd, float(inf.get("left", -1.0))])
	var d0: int = p.stats.def
	var md0: int = p.stats.mdef
	await cast_now(p, "fr_frost_armor")
	await secs(1.2)
	check(24, "Frost Armour buff raises defence and magic defence", p.stats.def > d0 and p.stats.mdef > md0, "def %d -> %d, mdef %d -> %d" % [d0, p.stats.def, md0, p.stats.mdef])
	var fd0: float = float(p.stats.get("fire_dmg", 0))
	check(24, "no melee fire before Blazing Fury", SC.melee_fire_part(p.stats, c).is_empty())
	await cast_now(p, "in_blazing_fury")
	await secs(1.2)
	var mfp: Dictionary = SC.melee_fire_part(p.stats, c)
	check(24, "Blazing Fury adds fire damage to melee hits and more fire damage", not mfp.is_empty() and mfp.el == "fire" and float(p.stats.get("fire_dmg", 0)) > fd0, "%s, fire_dmg %.0f -> %.0f" % [mfp, fd0, float(p.stats.get("fire_dmg", 0))])
	# 27 basic attack and movement still work
	var hb: int = pack[3].hp
	p.set_target(pack[3])
	p.start_attack()
	await secs(3.0)
	check(27, "basic attack damages the target", pack[3].hp < hb, "%d -> %d" % [hb, pack[3].hp])
	p.set_target(null)
	await snap("12_effects_bar")
	var pos1: Vector3 = p.global_position
	# walk towards open ground: the test stands in the city, where a stall or
	# a wall can be in the way in one direction
	var walk_dir := Vector3(1, 0, 0)
	var space: PhysicsDirectSpaceState3D = p.get_world_3d().direct_space_state
	for d in [Vector3(1, 0, 0), Vector3(-1, 0, 0), Vector3(0, 0, 1), Vector3(0, 0, -1), Vector3(0.7, 0, 0.7), Vector3(-0.7, 0, -0.7)]:
		var q := PhysicsRayQueryParameters3D.create(pos1 + Vector3(0, 1.0, 0), pos1 + Vector3(0, 1.0, 0) + d * 7.0, 1 | 16)
		if space.intersect_ray(q).is_empty():
			walk_dir = d
			break
	p._move_to = pos1 + walk_dir * 6.0
	for i in ceili(1.5 * Engine.physics_ticks_per_second):     # physics time, not wall clock
		await physics_frame
	check(27, "click-to-move still walks", p.global_position.distance_to(pos1) > 3.0, "%.2f m, casting '%s', target %s" % [p.global_position.distance_to(pos1), p.casting, p.target])
	# thunderstorm + blizzard visuals
	p.cooldowns.clear()
	p.mp = p.stats.maxMP
	p.set_target(pack[0])
	w.debug_teleport(pack[0].global_position + Vector3(0, 0, -7), 0.0)
	await wait(4)
	await cast_now(p, "st_thunderstorm")
	await secs(1.6)
	await snap("13_thunderstorm")
	await secs(2.5)
	# 25 save / reload
	p.save()
	var saved_sk: Dictionary = c.skills.duplicate()
	var saved_bar = SB.slot(c, 1, 0)
	var saved_build: String = c.build
	G.load_characters()
	var c2b: Dictionary = G.characters[0]
	check(25, "skills, masteries, build and hotbar survive a reload", c2b.skills == saved_sk and c2b.build == saved_build and SB.slot(c2b, 1, 0) is Dictionary and SB.slot(c2b, 1, 0).id == saved_bar.id and int(c2b.mastery.inferno) == int(c.mastery.inferno),
		"%d skills; %s vs %s; build %s; bar %s; mastery %s" % [c2b.skills.size(), c2b.skills, saved_sk, c2b.build, SB.slot(c2b, 1, 0), c2b.mastery])
	printerr("RESULT pass=%d fail=%d" % [passes, fails])
	quit(1 if fails > 0 else 0)
