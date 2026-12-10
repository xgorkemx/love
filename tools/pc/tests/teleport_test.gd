extends SceneTree
## City teleport test over real UDP (ENet on localhost): one GameServer with
## its world and one NetClient in this process, real economy (test mode off).
## Covers: a teleporter NPC in Dunhuang and in Constantinople on the server;
## each arrival spot is safe (walkable, level, above ground, clear of
## buildings, props and NPCs); the server refuses a journey away from a
## teleporter, to an unknown or wrong city and without the gold, and then
## changes nothing; a paid journey Dunhuang -> Constantinople and back takes
## the fee once, moves the server's player to the destination platform,
## saves it and tells the client; the player can walk on after arriving.
## Uses a temporary data folder; no player save is touched.
##   godot --headless --path pc -s ../tools/pc/tests/teleport_test.gd

const PORT := 24641
const PW := "test-pass-123"
var fails := 0
var passes := 0
var server
var cl: NetClient
var got: Array = []
var data_dir := ""
var TD
var TerrainS
var EC


func _initialize() -> void:
	_go.call_deferred()


func check(n: int, what: String, ok: bool, info := "") -> void:
	if ok:
		passes += 1
	else:
		fails += 1
	printerr("%s  #%d %s %s" % ["PASS" if ok else "FAIL", n, what, info])


func until(cond: Callable, max_frames := 600) -> bool:
	for i in max_frames:
		if cond.call():
			return true
		await process_frame
	return cond.call()


func _count(kind: String) -> int:
	return got.filter(func(e): return e[0] == kind).size()


func _last(kind: String):
	for k in range(got.size() - 1, -1, -1):
		if got[k][0] == kind:
			return got[k][1]
	return null


## Ask the server for a journey and wait for its answer.
func _tp(to: String) -> Dictionary:
	var before := _count("tp")
	cl.send({"t": "tp", "to": to, "rid": before + 1})
	await until(func(): return _count("tp") > before)
	var r = _last("tp")
	return r if r is Dictionary else {}


## Is the arrival spot of `city` safe? -> [ok, why]
func _safe(city: String) -> Array:
	var w = server.world
	var g: Vector3 = TD.gate_pos(city)
	if not TerrainS.walkable(g.x, g.z):
		return [false, "not walkable"]
	var h0: float = w.terrain.height_at(g.x, g.z)
	var lo := h0
	var hi := h0
	for i in 16:
		for r in [0.8, 1.6, 2.4]:
			var a := i * TAU / 16.0
			var h: float = w.terrain.height_at(g.x + sin(a) * r, g.z + cos(a) * r)
			lo = minf(lo, h)
			hi = maxf(hi, h)
	if hi - lo > 0.45:
		return [false, "ground not level (%.2f m)" % (hi - lo)]
	# nothing solid where a traveller stands (a capsule 0.5 m round, 2 m tall)
	var q := PhysicsShapeQueryParameters3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.5
	cap.height = 2.0
	q.shape = cap
	q.transform = Transform3D(Basis(), Vector3(g.x, h0 + 1.15, g.z))
	q.collision_mask = 0xFFFFFFFF
	var hits: Array = w.get_world_3d().direct_space_state.intersect_shape(q, 8)
	if not hits.is_empty():
		return [false, "blocked by %s" % str(hits[0].collider)]
	for n in w.npcs:
		var d := Vector2(n.global_position.x - g.x, n.global_position.z - g.z).length()
		if d < 2.0:
			return [false, "an NPC stands on it (%.1f m)" % d]
	return [true, "(ground %.2f, spread %.2f m)" % [h0, hi - lo]]


func _go() -> void:
	TD = load("res://scripts/logic/teleport_database.gd")
	TerrainS = load("res://scripts/world/terrain.gd")
	EC = load("res://scripts/logic/economy.gd")
	data_dir = "user://teleport_test_%d/" % Time.get_ticks_usec()
	server = load("res://scripts/net/game_server.gd").new()
	server.name = "GameServer"
	root.add_child(server)
	var ok_start: bool = server.start(PORT, data_dir, true, false) == OK and server.world != null
	check(1, "server starts with its world (real economy)", ok_start and not EC.TEST_MODE)
	if not ok_start:
		_end()
		return
	await until(func(): return server.world.get("_ready_done") == true, 2000)
	# 1 / 3: a teleporter in each city
	var tps := {}
	for n in server.world.npcs:
		if n.has_meta("teleport"):
			tps[String(n.get_meta("teleport"))] = n
	check(2, "Dunhuang has its teleporter NPC on the server", tps.has("dunhuang")
		and tps.dunhuang.global_position.distance_to(TD.npc_pos("dunhuang") + Vector3(0, tps.dunhuang.global_position.y, 0)) < 0.1,
		"(%s)" % String(tps.dunhuang.get_meta("npc_name")) if tps.has("dunhuang") else "")
	check(3, "Constantinople has its teleporter NPC on the server", tps.has("constantinople"),
		"(%s)" % String(tps.constantinople.get_meta("npc_name")) if tps.has("constantinople") else "")
	check(4, "each teleporter lists only the other city", TD.destinations("dunhuang") == ["constantinople"]
		and TD.destinations("constantinople") == ["dunhuang"])
	for city in ["dunhuang", "constantinople"]:
		var s := _safe(city)
		check(5 if city == "dunhuang" else 6, "the arrival platform in %s is safe (walkable, level, clear)" % TD.city_name(city), s[0], s[1])
	var in2: bool = TerrainS.in_city2(TD.gate_pos("constantinople").x, TD.gate_pos("constantinople").z)
	check(7, "the Constantinople platform is inside the city walls", in2)
	# a player
	cl = NetClient.new()
	root.add_child(cl)
	cl.authed.connect(func(_u, l): got.append(["authed", l]))
	cl.char_created.connect(func(ok, t, id): got.append(["created", [ok, t, id]]))
	cl.entered.connect(func(m): got.append(["entered", m]))
	cl.pos_fix.connect(func(p): got.append(["posfix", p]))
	cl.char_sync.connect(func(ch, _a): got.append(["csync", ch]))
	cl.teleport_result.connect(func(r): got.append(["tp", r]))
	cl.connect_to("127.0.0.1:%d" % PORT)
	await until(func(): return cl.server_ok)
	cl.register("traveller", PW)
	await until(func(): return _count("authed") > 0)
	cl.create_character({"archetype": "eastern", "gender": "female", "hair": 1, "skin": 0, "outfit": 0, "hat": false}, "Wanderer")
	await until(func(): return _count("created") > 0)
	var cr = _last("created")
	cl.enter(String(cr[2]) if cr is Array else "")
	await until(func(): return _count("entered") > 0)
	var p = server.players[cl.my_id].proxy if server.players.has(cl.my_id) else null
	check(8, "the player is in the world on the server", p != null)
	if p == null:
		_end()
		return
	var gold0: int = int(p.c.gold)
	# away from any teleporter
	p.global_position = Vector3(0, server.world.terrain.height_at(0, 60), 60)
	var r := await _tp("constantinople")
	check(9, "far from a teleporter the server refuses", not bool(r.get("ok", true)) and String(r.get("error", "")) == "far"
		and int(p.c.gold) == gold0, "(%s)" % String(r.get("msg", "")))
	# by the Dunhuang teleporter, without the gold
	var by: Vector3 = TD.npc_pos("dunhuang") + Vector3(-1.5, 0, 0)
	by.y = server.world.terrain.height_at(by.x, by.z)
	p.global_position = by
	await create_timer(1.1).timeout
	r = await _tp("constantinople")
	check(10, "without the fee the server refuses and changes nothing", not bool(r.get("ok", true)) and String(r.get("error", "")) == "gold"
		and int(p.c.gold) == gold0 and p.global_position.distance_to(by) < 0.01, "(%s)" % String(r.get("msg", "")))
	await create_timer(1.1).timeout
	r = await _tp("dunhuang")
	check(11, "Dunhuang cannot send you to Dunhuang", not bool(r.get("ok", true)) and String(r.get("error", "")) == "dest")
	await create_timer(1.1).timeout
	r = await _tp("atlantis")
	check(12, "an unknown city is refused", not bool(r.get("ok", true)) and String(r.get("error", "")) == "dest")
	# with the gold
	var fee: int = TD.fee("dunhuang", "constantinople")
	p.c.gold = fee * 2 + 1000
	var gold1: int = int(p.c.gold)
	await create_timer(1.1).timeout
	r = await _tp("constantinople")
	var g2: Vector3 = TD.gate_pos("constantinople")
	var flat := Vector2(p.global_position.x - g2.x, p.global_position.z - g2.z).length()
	check(13, "Dunhuang -> Constantinople: the server moves the player onto the platform", bool(r.get("ok", false)) and flat < 0.01
		and absf(p.global_position.y - server.world.terrain.height_at(g2.x, g2.z)) < 0.2, "(%s)" % String(r.get("msg", "")))
	check(14, "the fee is taken once, on the server", int(p.c.gold) == gold1 - fee, "(%d -> %d)" % [gold1, int(p.c.gold)])
	check(15, "the client is told where it arrives", r.get("pos") is Vector3 and (r.pos as Vector3).distance_to(p.global_position) < 0.01)
	var saved: Dictionary = server.db.character("traveller", String(cr[2]))
	var lp = saved.get("last_pos", [])
	check(16, "the journey is saved at once (gold and place)", int(saved.get("gold", -1)) == gold1 - fee and lp is Array and lp.size() >= 3
		and Vector2(float(lp[0]) - g2.x, float(lp[2]) - g2.z).length() < 1.0)
	await until(func(): return _count("csync") > 0 and int(_last("csync").get("gold", -1)) == gold1 - fee, 300)
	check(17, "the client's character sync carries the new gold", int(_last("csync").get("gold", -1)) == gold1 - fee if _last("csync") else false)
	# walk on after arriving: two short steps, reported like the client does
	var fixes: int = _count("posfix")
	var step: Vector3 = p.global_position
	for i in 3:
		await create_timer(0.35).timeout
		step += Vector3(1.2, 0, 0)
		step.y = server.world.terrain.height_at(step.x, step.z)
		cl.send_position(step, PI / 2, "Run")
	await create_timer(0.5).timeout
	check(18, "the player walks on after arriving (moves accepted, no correction)", _count("posfix") == fixes
		and p.global_position.distance_to(step) < 0.5, "(%.1f m from the platform)" % Vector2(p.global_position.x - g2.x, p.global_position.z - g2.z).length())
	# and back
	await create_timer(1.1).timeout
	r = await _tp("constantinople")
	check(19, "Constantinople cannot send you to Constantinople", not bool(r.get("ok", true)))
	await create_timer(1.1).timeout
	r = await _tp("dunhuang")
	var g1: Vector3 = TD.gate_pos("dunhuang")
	check(20, "Constantinople -> Dunhuang: back on the Dunhuang platform", bool(r.get("ok", false))
		and Vector2(p.global_position.x - g1.x, p.global_position.z - g1.z).length() < 0.01, "(%s)" % String(r.get("msg", "")))
	check(21, "the return fee is taken once", int(p.c.gold) == gold1 - fee - TD.fee("constantinople", "dunhuang"))
	# too fast again: the second request inside a second is refused, nothing paid
	var g_now: int = int(p.c.gold)
	r = await _tp("constantinople")
	check(22, "requests are rate-limited (nothing paid)", not bool(r.get("ok", true)) and int(p.c.gold) == g_now)
	# the fee can be changed
	TD.set_fee("dunhuang", "constantinople", 4000)
	check(23, "the fee is adjustable per route", TD.fee("dunhuang", "constantinople") == 4000 and TD.fee("constantinople", "dunhuang") == 4000)
	TD.FEES.clear()
	_end()


func _end() -> void:
	if cl:
		cl.queue_free()
	if server:
		server.queue_free()
	_rm(ProjectSettings.globalize_path(data_dir))
	printerr("teleport_test: %d passed, %d failed" % [passes, fails])
	quit(1 if fails > 0 else 0)


func _rm(path: String) -> void:
	if path == "" or not DirAccess.dir_exists_absolute(path):
		return
	for f in DirAccess.get_files_at(path):
		DirAccess.remove_absolute(path.path_join(f))
	for d in DirAccess.get_directories_at(path):
		_rm(path.path_join(d))
	DirAccess.remove_absolute(path)
