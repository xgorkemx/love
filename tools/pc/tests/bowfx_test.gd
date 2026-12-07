extends SceneTree
## Bow VFX pass 2: ribbons, sparks, lights, impacts, volley spreads.
## Run: godot --path pc -s ../tools/pc/tests/bowfx_test.gd (needs a window; set
## BOWFX_OUT=/some/dir/ to save screenshots).
var cam: Camera3D
var out := OS.get_environment("BOWFX_OUT") if OS.has_environment("BOWFX_OUT") else ""
var world: Node3D
var fails := 0

func _initialize() -> void:
	var env := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.09, 0.11, 0.15)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.35, 0.37, 0.42)
	e.glow_enabled = true
	e.glow_intensity = 1.0
	e.glow_bloom = 0.15
	env.environment = e
	root.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, 30, 0)
	sun.light_energy = 0.35
	root.add_child(sun)
	world = Node3D.new()
	root.add_child(world)
	var g := MeshInstance3D.new()
	var pm := PlaneMesh.new(); pm.size = Vector2(60, 60)
	g.mesh = pm
	var gm := StandardMaterial3D.new(); gm.albedo_color = Color(0.45, 0.4, 0.33)
	g.material_override = gm
	world.add_child(g)
	cam = Camera3D.new()
	root.add_child(cam)
	cam.fov = 50
	create_timer(120).timeout.connect(quit)
	Gfx._level = 2
	_run.call_deferred()

func _shot(name: String) -> void:
	await process_frame
	if out != "":
		root.get_viewport().get_texture().get_image().save_png(out + name + ".png")

func check(ok: bool, what: String) -> void:
	if not ok:
		fails += 1
	print("PASS " if ok else "FAIL ", what)

func _run() -> void:
	await create_timer(0.3).timeout
	# 1. each look in flight, side view
	cam.look_at_from_position(Vector3(7, 2.2, 6), Vector3(0, 1.2, 6))
	var i := 0
	for look in ["gold", "red", "blue", "storm", "blast", "silver"]:
		SkillFx.projectile(world, Vector3(-0.5 + i * 0.0, 1.2 + i * 0.25 - 0.6, -2), null, Vector3(-0.5, 1.2 + i * 0.25 - 0.6, 30), "arrow:" + look, 9.0)
		i += 1
	await create_timer(0.85).timeout
	check(SkillFx._lights > 0 and SkillFx._lights <= SkillFx.LIGHT_MAX, "flight lights within budget (%d)" % SkillFx._lights)
	var ribbons := world.get_children().filter(func(n): return n is SkillFx.Ribbon).size()
	check(ribbons == 6, "a ribbon per coloured arrow (%d)" % ribbons)
	await _shot("01_flight")
	for n in world.get_children():
		if n is SkillFx.Proj:
			n.queue_free()
	await create_timer(0.6).timeout
	# 2. impacts, one per look
	cam.look_at_from_position(Vector3(0, 4.5, -7), Vector3(0, 0.8, 3))
	var k := 0
	for look in ["gold", "red", "blue", "storm", "blast"]:
		var x := -6.0 + k * 3.0
		SkillFx.projectile(world, Vector3(x, 2.5, -3), null, Vector3(x, 1.0, 3), "arrow:" + look, 30.0)
		k += 1
	await create_timer(0.28).timeout
	await _shot("02_impacts")
	await create_timer(1.0).timeout
	check(SkillFx._lights == 0, "lights all gone after the hits (%d)" % SkillFx._lights)
	var pooled := SkillFx._pool.size()
	check(pooled > 10, "sparks and puffs returned to the pool (%d)" % pooled)
	# 3. volley spreads from above
	cam.look_at_from_position(Vector3(0, 16, 4), Vector3(0, 0, 9))
	var cols := {"narrow": -7.0, "medium": 0.0, "wide": 7.0}
	for sp in ["narrow", "medium", "wide"]:
		var half := float(SkillData.SPREADS[sp]) * 4.0 * 0.5
		var tgt := Node3D.new()
		world.add_child(tgt)
		tgt.global_position = Vector3(cols[sp], 1.0, 20)
		for a in 5:
			var fan := (a / 4.0 - 0.5) * 2.0
			SkillFx.projectile(world, Vector3(cols[sp], 1.4, 0), tgt, Vector3.ZERO, "arrow:silver", 14.0, Vector3(1, 0, 0) * fan * half)
	await create_timer(0.7).timeout
	await _shot("03_spreads")
	check(is_equal_approx(SkillData.volley_bend("pm_twin_arrows", 2), 0.4), "twin = narrow")
	check(SkillData.volley_bend("pm_trinity_volley", 5) > SkillData.volley_bend("pm_trinity_volley", 3), "wider fan with more arrows")
	check(SkillData.volley_bend("pm_true_shot", 1) == 0.0, "single arrow flies straight")
	# 4. pool reuse: puffs do not grow without bound
	var before := world.get_child_count()
	for r in 200:
		SkillFx.puff(world, Vector3(0, 1, 0), Color.WHITE, 0.1)
		await process_frame
	await create_timer(0.5).timeout
	check(world.get_child_count() - before < 40, "pooled puffs reused (%d new nodes)" % (world.get_child_count() - before))
	print("BOWFX: %d failed" % fails)
	quit(1 if fails > 0 else 0)
