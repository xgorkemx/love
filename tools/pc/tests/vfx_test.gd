extends SceneTree
## The effect library (Vfx) and the skill preview scenes.
## Run: godot --path pc -s ../tools/pc/tests/vfx_test.gd (needs a window; set
## SHOTS=/some/dir to save screenshots).
var cam: Camera3D
var out := OS.get_environment("SHOTS")
var world: Node3D
var fails := 0
var n := 0


func _initialize() -> void:
	var env := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.07, 0.08, 0.11)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.4, 0.42, 0.47)
	e.glow_enabled = true
	e.glow_intensity = 0.9
	e.glow_bloom = 0.12
	env.environment = e
	root.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, 30, 0)
	sun.light_energy = 0.5
	root.add_child(sun)
	world = Node3D.new()
	root.add_child(world)
	var g := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(200, 200)
	g.mesh = pm
	var gm := StandardMaterial3D.new()
	gm.albedo_color = Color(0.3, 0.29, 0.27)
	g.material_override = gm
	world.add_child(g)
	cam = Camera3D.new()
	root.add_child(cam)
	cam.fov = 50
	cam.make_current()
	if out != "":
		DirAccess.make_dir_recursive_absolute(out)
	create_timer(420).timeout.connect(func(): print("FAIL timed out"); quit(1))
	Gfx._level = 2
	_run.call_deferred()


func check(ok: bool, what: String, extra := "") -> void:
	n += 1
	if not ok:
		fails += 1
	print("PASS " if ok else "FAIL ", "#%d " % n, what, " ", extra)


func _grab() -> Image:
	await process_frame
	await process_frame
	return root.get_viewport().get_texture().get_image()


func _shot(name: String) -> Image:
	var img: Image = await _grab()
	if out != "":
		img.save_png(out.path_join(name + ".png"))
	return img


## How much of the picture around world x `wx` differs from picture `base`.
func _lit(img: Image, base: Image, wx: float) -> int:
	var c := cam.unproject_position(Vector3(wx, 1.2, 0))
	var half := absf(cam.unproject_position(Vector3(wx + 1.4, 1.2, 0)).x - c.x)
	var k := float(img.get_width()) / root.get_viewport().get_visible_rect().size.x
	var count := 0
	for y in range(0, img.get_height(), 4):
		for x in range(maxi(0, int((c.x - half) * k)), mini(img.get_width(), int((c.x + half) * k)), 4):
			var a := img.get_pixel(x, y)
			var b := base.get_pixel(x, y)
			if absf(a.r - b.r) + absf(a.g - b.g) + absf(a.b - b.b) > 0.12:
				count += 1
	return count


func _column_x(i: int) -> float:
	return (i - 3) * 3.0


func _run() -> void:
	await create_timer(0.3).timeout
	cam.look_at_from_position(Vector3(0, 5.5, 15), Vector3(0, 1.2, 0))
	var base: Image = await _grab()
	var els: Array = Vfx.ELEMENTS

	# 1. every element has a look with two layers and a light colour
	var whole := true
	for el in els:
		var p: Dictionary = Vfx.PRESETS.get(el, {})
		whole = whole and (p.get("layers", []) as Array).size() == 2 and p.has("light")
	check(whole and els.size() == 7, "seven element looks, each with a main and a detail layer")
	check(Vfx.of("arcane") == "dark" and Vfx.of("fire") == "fire" and Vfx.of("light") == "light" and Vfx.of("blood") == "phys" and Vfx.of("nonsense") == "phys",
		"the game's damage elements map to a look")

	# 2-5. each form, every element: emitters are made and something is drawn
	for form in Vfx.KINDS:
		var made := 0
		var movers: Array = []
		for i in els.size():
			var at := Vector3(_column_x(i), 1.2 if form in ["burst", "trail"] else 0.0, 0)
			match form:
				"burst": made += Vfx.burst(world, at, els[i], 1.2)
				"eruption": made += Vfx.eruption(world, at, els[i], 1.0, 1.0)
				"aura": made += Vfx.aura(world, at, els[i], 0.9, 1.0)
				"trail":
					var m := Node3D.new()
					world.add_child(m)
					m.global_position = at - Vector3(0, 0, 3)
					movers.append(m)
					made += Vfx.trail(m, els[i])
		var t0 := Time.get_ticks_msec()
		var last := t0
		while Time.get_ticks_msec() - t0 < (90 if form == "burst" else 600):
			await process_frame
			var now := Time.get_ticks_msec()
			for m in movers:
				m.global_position.z += 6.0 * (now - last) / 1000.0
			last = now
		var img: Image = await _shot("0%d_%s" % [Vfx.KINDS.find(form) + 1, form])
		var dark: Array = []
		for i in els.size():
			if _lit(img, base, _column_x(i)) < 6:
				dark.append(els[i])
		check(made == 14 and dark.is_empty(), "%s: two emitters per element, all seven visible" % form, "made %d, nothing seen for %s" % [made, dark])
		for m in movers:
			m.queue_free()
		await create_timer(1.9).timeout

	# 6. everything ended and went back to the pool
	check(Vfx.live() == 0 and Vfx.pooled() >= 28, "effects end by themselves and wait in the pool", "live %d, pooled %d" % [Vfx.live(), Vfx.pooled()])

	# 7. the next effects reuse them
	var made0 := Vfx.made
	var reused0 := Vfx.reused
	for el in els:
		Vfx.burst(world, Vector3(0, 1, 0), el, 1.0)
	check(Vfx.made == made0 and Vfx.reused == reused0 + 14, "a second round makes no new emitters", "made %d -> %d, reused +%d" % [made0, Vfx.made, Vfx.reused - reused0])
	await create_timer(1.4).timeout

	# 8. the budget: never more than MAX_LIVE at once
	var skipped0 := Vfx.skipped
	for i in 60:
		Vfx.burst(world, Vector3(randf_range(-6, 6), 1, randf_range(-3, 3)), els[i % els.size()], 1.0)
	check(Vfx.live() <= Vfx.MAX_LIVE and Vfx.skipped > skipped0, "sixty bursts at once stay inside the budget", "live %d of %d, skipped %d" % [Vfx.live(), Vfx.MAX_LIVE, Vfx.skipped - skipped0])
	await _shot("05_budget")
	await create_timer(1.5).timeout
	check(Vfx.live() == 0, "and all of them end", "live %d" % Vfx.live())

	# 9. distance: half at middle distance, nothing far away
	var near := Vfx.burst(world, Vector3(0, 1, 0), "fire", 1.0)
	var near_amount := 0
	for c in world.get_children():
		if c is GPUParticles3D and c.visible and String(c.get_meta("vfx_key", "")) == "fire/burst/0":
			near_amount = c.amount
	await create_timer(1.2).timeout
	var mid := Vfx.burst(world, Vector3(0, 1, -35), "fire", 1.0)
	var mid_amount := 0
	for c in world.get_children():
		if c is GPUParticles3D and c.visible and String(c.get_meta("vfx_key", "")) == "fire/burst/0":
			mid_amount = c.amount
	var far := Vfx.burst(world, Vector3(0, 1, -70), "fire", 1.0)
	check(near == 2 and mid == 1 and far == 0 and mid_amount * 2 <= near_amount + 1 and mid_amount > 0, "level of detail by distance",
		"layers near %d / middle %d / far %d, particles %d / %d" % [near, mid, far, near_amount, mid_amount])
	await create_timer(1.2).timeout

	# 10. the Low graphics level shows the main layer only
	Gfx._level = 0
	var low := Vfx.burst(world, Vector3(0, 1, 0), "ice", 1.0)
	Gfx._level = 2
	check(low == 1, "Low graphics: the main layer only", "layers %d" % low)
	await create_timer(1.2).timeout

	# 11. lights stay inside SkillFx's budget and go out
	for i in 14:
		Vfx.burst(world, Vector3(randf_range(-4, 4), 1, 0), "holy", 1.0, Color.WHITE, true)
	var lights := SkillFx._lights
	await create_timer(1.6).timeout
	check(lights > 0 and lights <= SkillFx.LIGHT_MAX and SkillFx._lights == 0, "flashes within the light budget, all gone afterwards", "%d of %d, then %d" % [lights, SkillFx.LIGHT_MAX, SkillFx._lights])

	# 12. a trail ends when what it follows is gone
	var mover := Node3D.new()
	world.add_child(mover)
	mover.global_position = Vector3(0, 1, 0)
	Vfx.trail(mover, "dark")
	await create_timer(0.3).timeout
	var while_alive := Vfx.live()
	mover.queue_free()
	await create_timer(1.8).timeout
	check(while_alive == 2 and Vfx.live() == 0, "a trail ends with what it follows", "live %d, then %d" % [while_alive, Vfx.live()])

	# 13. SkillFx's own effects now carry particles
	var before := Vfx.made + Vfx.reused
	SkillFx.nova(world, Vector3(-4, 0, 0), "fire", 2.5)
	SkillFx.nova(world, Vector3(4, 0, 0), "arcane", 2.5)
	SkillFx.sky_strike(world, Vector3(0, 0, 0), SkillFx.col("light"))
	SkillFx.shards(world, Vector3(0, 0, 3), 1.5, 8)
	SkillFx.meteor_impact(world, Vector3(0, 0, -5), 3.0)
	await create_timer(0.2).timeout
	await _shot("06_skillfx")
	check(Vfx.made + Vfx.reused - before >= 8, "nova, sky strike, shards and meteor impact use the library", "emitters %d" % (Vfx.made + Vfx.reused - before))
	await create_timer(1.6).timeout

	# 14. one preview scene per skill, nothing else
	var dir := "res://scenes/skill_preview/"
	var files: Array = []
	for f in DirAccess.get_files_at(dir):
		if f.ends_with(".tscn"):
			files.append(f.get_basename())
	var missing: Array = []
	for id in SkillData.SKILLS:
		if not id in files:
			missing.append(id)
	var extra := files.filter(func(f): return not SkillData.exists(f))
	check(missing.is_empty() and extra.is_empty() and files.size() == SkillData.SKILLS.size(), "a preview scene for every skill",
		"%d scenes, %d skills, missing %s, stale %s" % [files.size(), SkillData.SKILLS.size(), missing, extra])

	# 15-27. a skill of every kind really works on the dummies
	world.visible = false
	cam.current = false
	var samples := {
		"sb_crimson_gash": "bleed", "ar_sundering_nova": "", "ar_astral_wave": "", "pm_trinity_volley": "", "st_thunderstorm": "",
		"in_flame_bolt": "burn", "fr_frozen_ground": "", "in_meteor": "", "st_arc_chain": "", "fr_deep_freeze": "freeze",
		"in_ember_brand": "infuse", "fr_ice_aegis": "shield", "sb_killing_intent": "buff", "sb_edge_discipline": "",
	}
	for id in samples:
		var s: SkillPreview = load(dir + id + ".tscn").instantiate()
		s.auto = false
		root.add_child(s)
		var t0 := Time.get_ticks_msec()
		while not s.ready_to_cast and Time.get_ticks_msec() - t0 < 8000:
			await process_frame
		var why := s.cast() if s.ready_to_cast else "the stage did not start"
		t0 = Time.get_ticks_msec()
		while why == "" and not s.report.get("landed", false) and Time.get_ticks_msec() - t0 < 9000:
			await process_frame
		await create_timer(0.15).timeout
		if id == "in_flame_bolt":
			await _shot("07_preview_" + id)
		if id == "in_meteor":
			await _shot("08_preview_" + id)
		# statuses with a chance below 100 % may not take on one cast: give them a second
		await create_timer(0.35).timeout
		var r: Dictionary = s.finish_report() if s.ready_to_cast else {}
		var want := String(samples[id])
		var ok: bool = why == "" and bool(r.get("landed", false)) and int(r.get("emitters", 0)) > 0
		match r.get("mode", ""):
			"attack", "passive": ok = ok and int(r.get("hits", 0)) > 0 and int(r.get("dealt", 0)) > 0
			"self": ok = ok and want in r.get("buffs", [])
		if want in ["burn", "bleed", "freeze"]:
			ok = ok and (want in r.get("statuses", []) or SkillData.value(id, want + "_ch", 10, 100.0) < 100.0)
		check(ok, "preview %s (%s)" % [id, r.get("mode", "?")], "%s hits %d on %d, damage %d, statuses %s, buffs %s, emitters %d" % [why, int(r.get("hits", 0)),
			int(r.get("targets", 0)), int(r.get("dealt", 0)), r.get("statuses", []), r.get("buffs", []), int(r.get("emitters", 0))])
		s.queue_free()
		await process_frame
		await process_frame

	# 28. nothing was signed in or saved
	check(Game.account == "" and Game.characters.is_empty(), "the previews ran without an account and saved nothing")
	print("vfx_test: %d of %d passed" % [n - fails, n])
	quit(fails)
