extends SceneTree
## Monster AI: perception with a reaction delay, line of sight against the
## world layer, and the stuck guard. Runs in the single-player world on the
## local test account (restored by tools/pc/run_tests.sh).
##   godot --path pc -s ../tools/pc/tests/ai_test.gd   (needs a window / xvfb)
var fails := 0
var passes := 0
const MON := "res://scripts/world/monster.gd"


func _initialize() -> void:
	_go.call_deferred()


func check(what: String, ok: bool, info := "") -> void:
	if ok:
		passes += 1
	else:
		fails += 1
	printerr("%s  %s %s" % ["PASS" if ok else "FAIL", what, info])


func secs(t: float) -> void:
	await create_timer(t).timeout


## Wait `t` seconds of physics time. On a slow (software-rendered) test machine
## Godot runs at most 8 physics steps per frame, so wall-clock timers run far
## ahead of the game's physics; anything that moves is timed with this.
func psecs(t: float) -> void:
	var steps := ceili(t * Engine.physics_ticks_per_second)
	for i in steps:
		await physics_frame


func _wall(w: Node3D, at: Vector3, size: Vector3) -> StaticBody3D:
	var b := StaticBody3D.new()
	b.collision_layer = 1
	var cs := CollisionShape3D.new()
	var bx := BoxShape3D.new()
	bx.size = size
	cs.shape = bx
	b.add_child(cs)
	w.add_child(b)
	b.global_position = at
	return b


func _go() -> void:
	var G = root.get_node("Game")
	G.account = "hudtest"
	G.select_server(G.SERVERS[0])
	G.current = G.characters[0]
	change_scene_to_file("res://scenes/world.tscn")
	while current_scene == null or not current_scene.get("_ready_done"):
		await process_frame
	var w = current_scene
	var p = w.player
	var S = load(MON).S
	# a quiet, flat-ish test field away from the spawn zones
	var base := Vector3(-40.0, 0.0, 260.0)
	var at := func(x: float, z: float) -> Vector3:
		return Vector3(base.x + x, w.terrain.height_at(base.x + x, base.z + z), base.z + z)
	var mon = load(MON).new()
	w.add_child(mon)
	mon.setup("wolf", 10, at.call(0.0, 0.0), w.terrain)
	await secs(0.5)
	# 1. far away: not noticed
	p.global_position = at.call(30.0, 0.0)
	p._move_to = Vector3.INF
	await secs(1.0)
	check("a player beyond the aggro range is ignored", mon.state in [S.IDLE, S.WANDER] and mon.target == null)
	# 2. in range behind a wall: not noticed
	mon.state = S.IDLE
	mon._timer = 99.0
	mon.global_position = at.call(0.0, 0.0)
	var wall := _wall(w, at.call(3.0, 0.0) + Vector3(0, 2.5, 0), Vector3(0.6, 8.0, 8.0))
	p.global_position = at.call(6.0, 0.0)
	await secs(1.2)
	check("not noticed through a wall", mon.target == null and mon.state == S.IDLE, "state %d" % mon.state)
	# 3. wall gone: noticed after the reaction delay, not at once
	wall.queue_free()
	await physics_frame
	var t0 := Time.get_ticks_msec()
	while mon._spotted == null and mon.target == null and Time.get_ticks_msec() - t0 < 3000:
		await physics_frame
	check("noticed once in sight", mon._spotted != null or mon.target != null)
	check("does not charge at once (reaction delay)", mon.state != S.CHASE and mon.state != S.ATTACK, "state %d" % mon.state)
	await psecs(0.6)
	check("charges after the reaction delay", mon.state in [S.CHASE, S.ATTACK] and mon.target == p, "state %d" % mon.state)
	# 4. stuck while walking home: put back at the spawn
	p.global_position = at.call(200.0, 0.0)
	mon.global_position = at.call(10.0, 0.0)
	mon._go_home()
	var block := _wall(w, at.call(9.0, 0.0) + Vector3(0, 2.0, 0), Vector3(0.6, 8.0, 12.0))
	await psecs(4.5)
	var home_d: float = Vector2(mon.global_position.x - mon.home.x, mon.global_position.z - mon.home.z).length()
	check("a monster that cannot walk home is put back at its spawn", home_d < 2.0 and mon.state != S.RETURN, "%.1f m from home, state %d" % [home_d, mon.state])
	block.queue_free()
	# 5. wander into a wall gives up instead of walking forever (a player
	# within the active range, out of aggro range, keeps the monster awake)
	p.global_position = at.call(40.0, 0.0)
	await psecs(0.2)
	mon.state = S.WANDER
	mon._wander_to = at.call(-8.0, 0.0)
	var block2 := _wall(w, at.call(-2.0, 0.0) + Vector3(0, 2.0, 0), Vector3(0.6, 8.0, 12.0))
	await psecs(4.5)
	check("a blocked wander gives up", mon.state == S.IDLE and mon.is_awake(), "state %d awake %s" % [mon.state, mon.is_awake()])
	block2.queue_free()
	# 5b. nobody near: the monster sleeps (no physics), wakes when a player comes
	p.global_position = at.call(200.0, 0.0)
	await secs(1.2)                      # the check runs every LOD_STEP (0.5 s)
	check("a monster far from every player sleeps", not mon.is_awake() and not mon.is_physics_processing())
	p.global_position = at.call(40.0, 0.0)
	await secs(1.2)
	check("and wakes when a player comes near", mon.is_awake() and mon.is_physics_processing())
	# 6. perception is not every frame
	check("perception runs at SENSE_HZ", is_equal_approx(load(MON).SENSE_HZ, 8.0))
	mon.queue_free()
	printerr("RESULT pass=%d fail=%d" % [passes, fails])
	quit(1 if fails > 0 else 0)
