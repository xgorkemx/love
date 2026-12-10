extends SceneTree
## The land outside the walls: settlements and boss arenas on their pads, the
## irregular rim with valleys open round every monster ground, the brooks and
## their bridges, the green land and its grass carpet, the edge walls
## and the server's walk limit, the distant ranges, the herds and birds, the
## region plants and landmarks, and the region ambience. Runs in the
## single-player world on the local test account (restored by
## tools/pc/run_tests.sh).
##   godot --path pc -s ../tools/pc/tests/outskirts_test.gd   (needs a window / xvfb)
var fails := 0
var passes := 0
# loaded, not named: this script compiles before the Game autoload exists
var Sites
var TerrainS
var WildsS
var SoundS


func _initialize() -> void:
	_go.call_deferred()


func check(what: String, ok: bool, info := "") -> void:
	if ok:
		passes += 1
	else:
		fails += 1
	printerr("%s  %s %s" % ["PASS" if ok else "FAIL", what, info])


func _go() -> void:
	Sites = load("res://scripts/logic/sites.gd")
	TerrainS = load("res://scripts/world/terrain.gd")
	WildsS = load("res://scripts/world/wilds.gd")
	SoundS = load("res://scripts/logic/sound.gd")
	var G = root.get_node("Game")
	G.account = "hudtest"
	G.select_server(G.SERVERS[0])
	G.current = G.characters[0]
	change_scene_to_file("res://scenes/world.tscn")
	while current_scene == null or not current_scene.get("_ready_done"):
		await process_frame
	var w = current_scene
	var t = w.terrain
	var o = w.outskirts

	# ---- settlements, landmarks and arenas
	var empty := []
	for s: Dictionary in Sites.SITES:
		var n := 0
		for f: Array in o.footprints:
			if Vector2(f[1], f[2]).distance_to(Vector2(s.x, s.z)) < float(s.r) + 6.0:
				n += 1
		if n == 0:
			empty.append(s.id)
	check("every site has its buildings", empty.is_empty(), str(empty))
	var wet := []
	for s: Dictionary in Sites.SITES:
		var off: float = float(s.get("pond", 0.0)) + 3.0 if s.has("pond") else 0.0
		if t.height_at(s.x + off, s.z) < TerrainS.RIVER_Y + 0.5:
			wet.append(s.id)
	check("no site stands in water", wet.is_empty(), str(wet))
	var arenas := {"tusk": "oldTusk", "moon": "moonfang", "nest": "matriarch", "colossus": "colossus"}
	var far := []
	for id: String in arenas:
		var s: Dictionary = Sites.site(id)
		var best := INF
		for m in w.monsters:
			if m.key == arenas[id]:
				best = minf(best, Vector2(m.global_position.x, m.global_position.z).distance_to(Vector2(s.x, s.z)))
		if best > 8.0:
			far.append("%s %.0f m" % [id, best])
	check("each boss stands in its arena", far.is_empty(), str(far))

	# ---- the rim: irregular, closed at the edge, open round monster grounds
	var shut := []
	for c: Vector3 in t.clearings:
		if t.rim(c.x, c.y) > 0.05:
			shut.append(c)
	check("rim mountains leave every monster ground and site open", shut.is_empty(), str(shut.slice(0, 4)))
	var stuck := 0
	for m in w.monsters:
		var mp := Vector2(m.global_position.x, m.global_position.z)
		if mp.x > TerrainS.HALF:
			# the east is mountains with the plains round Constantinople cut in
			if not TerrainS.PLAINS.grow(-10.0).has_point(mp):
				stuck += 1
		elif t.rim(mp.x, mp.y) > 0.35:
			stuck += 1
	check("no monster spawns on the rim slopes", stuck == 0, "%d" % stuck)
	var open_edge := 0
	var feet := []
	for i in 360:
		var a := TAU * i / 360.0
		var d := Vector2(cos(a), sin(a))
		var e: Vector2 = d * (TerrainS.WALK_LIMIT / maxf(absf(d.x), absf(d.y)))
		if t.rim(e.x, e.y) < 0.9:
			open_edge += 1
		var r := 100.0
		while r < 900.0 and t.rim(d.x * r, d.y * r) < 0.5:
			r += 4.0
		feet.append(r * maxf(absf(d.x), absf(d.y)))     # as a fraction of the square's reach
	check("mountains close the edge all the way round", open_edge == 0, "%d bearings open" % open_edge)
	feet.sort()
	check("the rim's foot wanders (no square frame)", feet[-1] - feet[0] > 80.0, "%.0f-%.0f m" % [feet[0], feet[-1]])

	# ---- the edge: walls on the client, the walk limit on the server side
	var L: float = TerrainS.WALK_LIMIT
	var space: PhysicsDirectSpaceState3D = w.get_world_3d().direct_space_state
	# (the west edge: the east now runs on through the ravine to Constantinople)
	var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(-L + 6.0, 60.0, 30.0), Vector3(-L - 12.0, 60.0, 30.0)))
	check("an invisible wall stands at the walk limit", not hit.is_empty() and String(hit.collider.name) == "WorldEdge", str(hit.get("collider")))
	var p = w.player
	var home: Vector3 = p.global_position
	p.global_position = Vector3(-L + 1.0, t.height_at(-L + 1.0, 0.0), 0.0)
	p._net_t = Time.get_ticks_msec() - 500
	var out_ok: bool = p.net_move(Vector3(-L - 0.8, t.height_at(-L - 0.8, 0.0), 0.0), 0.0)
	p._net_t = Time.get_ticks_msec() - 500
	var in_ok: bool = p.net_move(Vector3(-L + 1.6, t.height_at(-L + 1.6, 0.0), 0.0), 0.0)
	check("the server refuses a step past the walk limit", not out_ok and in_ok, "out %s in %s" % [out_ok, in_ok])
	p.global_position = home

	# ---- distant ranges
	var hz = w.horizon
	var hm: ArrayMesh = hz.mesh as ArrayMesh
	check("distant ranges ring the region", hm != null and hm.get_aabb().size.x > 4000.0 and hm.get_aabb().end.y > 250.0, str(hm.get_aabb() if hm else null))

	# ---- region plants and landmarks
	var n = w.nature
	var kinds := []
	for k in ["@reeds", "@willow", "@poplar", "@tamarisk"]:
		if not n._meshes.has(k):
			kinds.append(k)
	check("willows, poplars, reeds and tamarisk are planted", kinds.is_empty(), "missing " + str(kinds))
	var flowers := 0
	var arches := 0
	var camels := 0
	for c in n.get_children():
		if c is MultiMeshInstance3D and c.multimesh.use_custom_data:
			flowers += c.multimesh.instance_count
		elif c is Node3D and String(c.scene_file_path).ends_with("rock_arch.glb"):
			arches += 1
		elif c is Node3D and String(c.scene_file_path).ends_with("camel_skeleton.glb"):
			camels += 1
	check("flower fields bloom in the meadows", flowers > 3000, "%d blossoms" % flowers)
	check("arches and camel bones in the dunes", arches >= 3 and camels >= 3, "%d arches, %d skeletons" % [arches, camels])

	# ---- brooks, bridges and the green land
	var dry := []
	for k in TerrainS.STREAMS.size():
		var st: Array = TerrainS.STREAMS[k]
		for j in st.size() - 1:
			var mid: Vector2 = (st[j] + st[j + 1]) * 0.5
			if t.height_at(mid.x, mid.y) > TerrainS.RIVER_Y - 0.3:
				dry.append("%d at %s" % [k, mid])
	check("every brook holds water all along", dry.is_empty(), str(dry.slice(0, 4)))
	var bl: Array = TerrainS.bridges()
	var bk := {}
	for b: Dictionary in bl:
		bk[b.kind] = int(bk.get(b.kind, 0)) + 1
	check("5-8 bridges: every road over water, footbridges on the paths", bl.size() >= 5 and bl.size() <= 8 and int(bk.get("stream", 0)) >= 4 and int(bk.get("river", 0)) >= 1 and int(bk.get("foot", 0)) >= 2, str(bk))
	var wet_feet := []
	for b: Dictionary in bl:
		var bp: Vector2 = b.p
		var down := space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(bp.x, 60.0, bp.y), Vector3(bp.x, -6.0, bp.y)))
		if down.is_empty() or float(down.position.y) < TerrainS.RIVER_Y + 0.8:
			wet_feet.append("%s %s" % [b.kind, bp])
	check("every bridge has a deck above the water", wet_feet.is_empty(), str(wet_feet))
	var lands := 0
	var grassy := 0
	for gx in range(-300, 560, 23):
		for gz in range(-170, 470, 23):
			if maxf(absf(gx), absf(gz)) < TerrainS.CITY_HALF + 20.0 or Sites.clear_at(gx, gz) or t.height_at(gx, gz) < TerrainS.RIVER_Y + 0.5:
				continue
			if gx > 470 and TerrainS.line_dist(Vector2(gx, gz), TerrainS.RAVINE) < 100.0:
				continue                # the Nightshade Ravine's mouth: rock and dry ground
			var lay: int = t.layer_at(gx, gz)
			if lay == 4 or lay == 5:
				continue
			lands += 1
			if lay == 0 or lay == 1:
				grassy += 1
	check("the land between the dunes and the pines is grass", lands > 300 and grassy > lands * 0.9, "%d of %d" % [grassy, lands])
	var west_sand := 0
	var west_n := 0
	var mid_sand := 0
	for gz in range(-200, 320, 20):
		for gx in range(-560, -440, 20):
			west_n += 1
			if t.layer_at(gx, gz) == 2:
				west_sand += 1
		for gx in range(-310, -160, 20):
			if t.layer_at(gx, gz) == 2 and t.height_at(gx, gz) > TerrainS.RIVER_Y + 0.5:
				mid_sand += 1
	check("the dunes keep only the far west", west_sand > west_n / 4 and mid_sand == 0, "west %d of %d sand, %d sand further east" % [west_sand, west_n, mid_sand])
	check("a grass carpet grows round the camera", w.grass != null and w.grass.multimesh.instance_count > 1000, str(w.grass.multimesh.instance_count if w.grass else 0))
	var brook: Vector2 = TerrainS.STREAMS[1][4]
	check("the brooks have names", w.area_name(Vector3(brook.x, 0, brook.y)) == "Willow Creek", w.area_name(Vector3(brook.x, 0, brook.y)))

	# ---- herds, birds, ambience
	var wl = w.wilds
	var heads := 0
	for h: Array in WildsS.HERDS:
		heads += int(h[3])
	check("herds of sheep and horses graze", wl.animals.size() == heads, "%d animals" % wl.animals.size())
	check("bird flocks fly", wl.birds.size() >= 30, "%d birds" % wl.birds.size())
	# stand by the first herd for a while: someone walks or lowers a head
	var herd: Vector2 = WildsS.HERDS[0][1]
	p.global_position = Vector3(herd.x - 12.0, t.height_at(herd.x - 12.0, herd.y), herd.y)
	var before := []
	for a: Dictionary in wl.animals:
		before.append([(a.root as Node3D).position, (a.head as Node3D).rotation.x])
	w.time_of_day = 11.0
	await create_timer(12.0).timeout
	var moved := 0
	for i in wl.animals.size():
		var a: Dictionary = wl.animals[i]
		if (a.root as Node3D).position.distance_to(before[i][0]) > 0.3 or absf((a.head as Node3D).rotation.x - float(before[i][1])) > 0.05:
			moved += 1
	check("herd animals move and graze", moved >= 3, "%d of %d" % [moved, wl.animals.size()])
	var shown := 0
	for b: Dictionary in wl.birds:
		if (b.root as Node3D).visible:
			shown += 1
	check("birds are out by day", shown > 0, "%d visible" % shown)
	var dw: Dictionary = wl.weights_at(-450.0, 0.0, 1.0)
	var rp: Vector2 = TerrainS.RIVER[2]
	var rw: Dictionary = wl.weights_at(rp.x, rp.y, 1.0)
	var fw: Dictionary = wl.weights_at(-60.0, -470.0, 1.0)
	var mw: Dictionary = wl.weights_at(380.0, 330.0, 1.0)
	var nw: Dictionary = wl.weights_at(380.0, 330.0, 0.0)
	check("ambience: sand wind in the dunes", float(dw.desert) > 0.8 and float(dw.meadow) < 0.2, str(dw))
	check("ambience: water by the river", float(rw.river) > 0.9, str(rw))
	var bw: Dictionary = wl.weights_at(brook.x, brook.y, 1.0)
	check("ambience: water by the brooks", float(bw.river) > 0.6, str(bw))
	check("ambience: pines in the north", float(fw.forest) > 0.5, str(fw))
	check("ambience: birds in the meadows by day, crickets at night", float(mw.meadow) > 0.5 and float(nw.night) > 0.8 and float(nw.meadow) < 0.05, "%s / %s" % [mw, nw])
	# the mix follows the player into the dunes
	p.global_position = Vector3(-450.0, t.height_at(-450.0, 0.0), 0.0)
	await create_timer(5.0).timeout
	var mix: Dictionary = SoundS.ambience()
	check("the ambience mix crossfades to the dunes", mix.has("desert") and float(mix.desert) > float(mix.get("meadow", 1.0)) + 0.3, str(mix))
	check("sand blows in the dunes", wl.sand.emitting and wl.sand_wisps.emitting)
	p.global_position = home

	printerr("Results: %d passed, %d failed" % [passes, fails])
	quit(1 if fails > 0 else 0)
